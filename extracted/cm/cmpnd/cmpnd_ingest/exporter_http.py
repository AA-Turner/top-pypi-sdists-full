"""Async batch exporter for traces and spans: the HTTP transport.

Split out of :mod:`cmpnd.exporter`, which keeps the "who is the current
exporter" registry. The two imports at the top of this module are the reason for
the split: ``gzip`` needs ``zlib`` and ``httpx`` reaches ``_ssl`` through
httpcore and anyio, so a build without them could not so much as *define* a
trace object while this code sat in the module every trace-producing path
imports. Nothing above the transport needs either.

It is reachable as ``cmpnd.exporter_http`` — the same module object, aliased
there by the SDK — and as :mod:`cmpnd_ingest.exporter_http`, which is where it
lives. The second name is what lets a producer that is not a DSPy program
install the transport without installing dspy; see this package's README.
"""

from __future__ import annotations

import _queue
import asyncio
import collections
import contextvars
import functools
import gzip
import json
import logging
import math
import os
import queue
import sys
import threading
import time
import urllib.parse
import weakref
from collections.abc import Awaitable, Callable, Coroutine
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, TypeVar, cast

import httpx

from . import (
    client_floor,
    network,
    process_local,
    program_names,
    queue_budget,
    rejections,
    retry,
    user_agent,
)
from . import sender as process_sender
from .bodies import SealedBody, completed_trace_body, span_body, trace_finalize_body, trace_start_body
from .endpoints import Addresses, Endpoints, answers_a_missing_route
from .protocols import EvalRunRecord, ExporterConfig, OptimizationRunRecord, TraceSink
from .record_stream import RecordStream, expected_sequence
from .run_closed import closed_run_status
from .span_context import ExportContext
from .trace_records import ClosedSpan, CompletedTrace, TraceStart

# Named for the module this code used to live in, not for the one it lives in
# now: the per-flush "cmpnd: published N records" line is a
# user-visible INFO log, and a logger rename would silently break anyone who
# filters or levels on `cmpnd.exporter`.
logger = logging.getLogger("cmpnd.exporter")

# Every exporter body ships gzipped. The motivation is bandwidth on
# multithreaded GEPA runs over cached LM calls — the same pressure that used to
# drive thinning adapter spans, which stripped the inputs/outputs people want
# when debugging an adapter. Compressing the wire instead lets the SDK send the
# full span data. serve transparently inflates these via httpx.DecompressRequest.
_GZIP_HEADERS = {"Content-Encoding": "gzip"}


def _export_error_detail(exc: Exception) -> str:
    """Keep delivery errors useful in background logs without dumping response bodies."""

    cause = exc.__cause__ if isinstance(exc, ExportRetriesExhausted) else exc
    refusal = retry.proxy_refusal(cause) if cause is not None else None
    if refusal is not None:
        return (
            f"the proxy refused to open a tunnel to the server ({rejections.bounded(refusal, 200)}); "
            "check HTTPS_PROXY and NO_PROXY"
        )
    if not isinstance(cause, httpx.HTTPStatusError):
        return rejections.bounded(str(exc), 600)
    response = cause.response
    detail = f"HTTP {response.status_code} for {cause.request.method} {cause.request.url.path}"
    if cause is not exc:
        detail = f"{rejections.bounded(str(exc), 600)}; {detail}"
    try:
        body = response.json()
    except (ValueError, httpx.ResponseNotRead):
        return detail
    if isinstance(body, dict):
        for key in ("error", "error_code", "upgrade", "field"):
            value = body.get(key)
            if isinstance(value, str) and value:
                detail += f"; {key}={rejections.bounded(value)}"
    return detail


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def _encode_json(method: str, path: str, payload: Any) -> bytes:
    """Gzipped JSON for ``payload``, sent as ``method`` to ``path``."""
    return _encode_text(method, path, json.dumps(payload))


def _encode_text(_method: str, _path: str, text: str) -> bytes:
    """Gzip a serialized body sent as ``method`` to ``path``.

    The one place every JSON body the transport sends passes, whichever way it was
    serialized, so `python-sdk/scripts/capture_review_run.py` hooks it, route and all,
    to capture a run's requests.
    """
    return gzip.compress(text.encode("utf-8"), _GZIP_LEVEL)


# Compression is nearly all of a body's encoding cost. On 5.8 MB of DSPy-shaped spans
# level 6 took 118 ms and level 9 222 ms, for bodies 1% larger (a ratio of 2.95
# against 2.97), measured on a laptop. serve's decompression costs the same either way.
_GZIP_LEVEL = 6


# The most serialized JSON one request carries when the transport packs records into
# it, well under serve's 25 MiB body limit. A backlog of one trace's spans goes out as
# several requests of this size rather than one serve would refuse. A single record
# past it still goes, alone.
_REQUEST_BYTES = 4 * 1024 * 1024

# The process-wide memory budget for unsent records when a producer's config names
# none. ``cmpnd.configuration.Config.max_queue_bytes`` derives it.
DEFAULT_MAX_QUEUE_BYTES = 128 * 1024 * 1024

# The share of the budget kept for the records that start and end traces: spans may
# fill the rest. An eighth of the default holds thousands of trace starts and finalizes.
_LIFECYCLE_SHARE = 8

# What a queued record costs beside its body: the ExportItem and its attribute dict.
_ITEM_BYTES = 512

# How long a lane's client keeps an idle connection open: past the flush interval and
# under serve's idle timeout of 120 seconds (serve/cmd/cmpnd-serve/main.go).
_KEEPALIVE_SECONDS = 60.0

# How long a cancelled leftover send may take to unwind before its unsent records are
# counted, so one the server accepted as the timeout passed is not also counted dropped.
_CANCEL_GRACE_SECONDS = 0.1

# What an eval or optimization record is counted as. Their bodies are the producer's
# live objects, read when they are sent, so the queue holds no copy to measure. They
# are a handful per run.
_UNMEASURED_RECORD_BYTES = 4096


@dataclass(frozen=True)
class _Body:
    """One encoded request body and the records it carries."""

    method: str
    path: str
    content: bytes
    # Indexes into the records the body was packed from.
    records: tuple[int, ...]


def _body(method: str, path: str, text: str, records: tuple[int, ...]) -> _Body:
    return _Body(method, path, _encode_text(method, path, text), records)


def _encode_one(method: str, path: str, payload: Any) -> _Body:
    return _body(method, path, json.dumps(payload), (0,))


def _encode_next_spans(
    path: str, spans: list[dict[str, Any]], start: int, first: str | None
) -> tuple[_Body, int, str | None]:
    """The next ``{"spans": [...]}`` body of at most ``_REQUEST_BYTES``, from ``spans[start]`` on.

    Returns the body, where the next one starts, and that span serialized, so each span
    is serialized once. ``first`` is ``spans[start]`` serialized, when the call before
    already did it. The joined text is byte for byte what ``json.dumps`` gives for the
    body's spans. One body at a time keeps a backlog's encoded copy to the bodies being
    sent, where encoding a whole trace first held all of it at once.
    """
    limit = _REQUEST_BYTES
    parts: list[str] = []
    size = len('{"spans": []}') - 2  # The first span needs no separator.
    index = start
    part = first if first is not None else json.dumps(spans[start])
    while True:
        parts.append(part)
        size += len(part) + 2
        index += 1
        if index == len(spans):
            part = None
            break
        part = json.dumps(spans[index])
        if size + len(part) + 2 > limit:
            break
    text = '{"spans": [' + ", ".join(parts) + "]}"
    return _body("POST", path, text, tuple(range(start, index))), index, part


@dataclass(frozen=True)
class _SplitTrace:
    index: int


def _trace_part(trace: dict[str, Any], index: int) -> str | _SplitTrace:
    """Stop at the first span past the budget instead of copying an unbounded trace."""
    if not trace.get("spans"):
        return json.dumps(trace)
    # completed_trace_body puts spans last. json.dumps escapes non-ASCII, so the
    # length of each piece is its inflated byte count, including punctuation.
    prefix = json.dumps({k: v for k, v in trace.items() if k != "spans"})[:-1] + ', "spans": ['
    size = len(prefix)
    parts: list[str] = []
    for span in trace["spans"]:
        part = json.dumps(span)
        size += len(part) + 2  # A separator, or the closing ]} for the last span.
        if size > _REQUEST_BYTES:
            return _SplitTrace(index)
        parts.append(part)
    return prefix + ", ".join(parts) + "]}"


def _encode_next_traces(
    traces: list[dict[str, Any]], start: int, first: str | _SplitTrace | None
) -> tuple[_Body | _SplitTrace, int, str | _SplitTrace | None]:
    """The next full-trace body of at most ``_REQUEST_BYTES``, from ``traces[start]`` on:
    one trace alone, several as a list, both to ``/traces``, which takes either shape.

    Returns the body, where the next one starts, and that trace serialized, as
    ``_encode_next_spans`` does, so a backlog's encoded copy is the bodies being sent.
    A trace larger than the limit uses the streaming routes.
    """
    limit = _REQUEST_BYTES
    parts: list[str] = []
    size = 0
    index = start
    part = first if first is not None else _trace_part(traces[start], start)
    if isinstance(part, _SplitTrace):
        return part, start + 1, None
    while True:
        parts.append(part)
        size += len(part) + 2
        index += 1
        if index == len(traces):
            part = None
            break
        part = _trace_part(traces[index], index)
        if isinstance(part, _SplitTrace) or size + len(part) + 2 > limit:
            break
    records = tuple(range(start, index))
    if len(parts) == 1:
        return _body("POST", "/api/v1/traces", parts[0], records), index, part
    return _body("POST", "/api/v1/traces", "[" + ", ".join(parts) + "]", records), index, part


@dataclass(frozen=True)
class _TraceEntries:
    starts: int
    spans: collections.Counter[str]

    @property
    def total(self) -> int:
        return 1 + self.starts + sum(self.spans.values())


# What one batch accepted, dropped and errored, for its INFO line, and how many of its
# queue entries its sends have settled, whatever their outcome. Batches of one lane run
# side by side, so the lane's totals cannot tell them apart.
_batch_tally: contextvars.ContextVar[list[int] | None] = contextvars.ContextVar("cmpnd_batch_tally", default=None)


def _settle(entries: int) -> None:
    """Record that the batch's sends have accounted for ``entries`` more queue entries.

    A shutdown that cancels the batch counts the rest as unsent (``_drop_unsent``).
    Entries, not records: a full trace publishes its spans too, from one entry.
    """
    tally = _batch_tally.get()
    if tally is not None:
        tally[3] += entries


def _send_json(client: httpx.Client, method: str, path: str, payload: Any) -> httpx.Response:
    """POST/PATCH/PUT ``payload`` as gzipped JSON.

    Encodes with the stdlib ``json`` (same as httpx's ``json=`` would) and
    gzips the bytes, tagging ``Content-Encoding: gzip``. The client's default
    ``Content-Type: application/json`` header is left intact — only the
    encoding is added — so the server still reads JSON, just inflated first.

    """
    return client.request(method, path, content=_encode_json(method, path, payload), headers=_GZIP_HEADERS)


# Backpressure, not unavailability: the server wants the record shed, so the
# caller counts it as *dropped* and it is never retried — not even carrying a
# retryable flag. Named because that exemption is the one thing the contract's
# body-flag read must not be able to override.
_SHED_STATUS = 429


def _error_text(response: httpx.Response) -> str:
    """The ``error`` field of a refusal, else its body, shortened for a log line."""
    try:
        error = response.json().get("error")
    except (ValueError, AttributeError):
        error = None
    text = error if isinstance(error, str) and error else (response.text or "").strip()
    return text[:200] or "no detail"


class ExportRetriesExhausted(RuntimeError):
    """A data POST rode through transient answers until its budget ran out.

    Distinct from the underlying status error so the exhaustion — not whichever
    blip happened to be last — is what a caller sees and classifies, and so the
    count and the window it covered can be named in the message.
    """


_DEFAULT_HTTP_TIMEOUT_SECONDS = 30.0


def _http_timeout_seconds(phase: str) -> float:
    name = f"CMPND_INGEST_{phase}_TIMEOUT_SECONDS"
    value = os.getenv(name)
    if value is None:
        return _DEFAULT_HTTP_TIMEOUT_SECONDS
    try:
        seconds = float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a finite, positive number of seconds") from exc
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"{name} must be a finite, positive number of seconds")
    return seconds


def _http_timeout() -> httpx.Timeout:
    return httpx.Timeout(
        connect=_http_timeout_seconds("CONNECT"),
        read=_http_timeout_seconds("READ"),
        write=_http_timeout_seconds("WRITE"),
        pool=_http_timeout_seconds("POOL"),
    )


def _is_retryable_export_error(exc: BaseException) -> bool:
    """Whether a failed data send is a transient delivery blip worth retrying.

    A failed *response* is classified by the platform's retryable-error contract
    (``cmpnd.retry``): the body's ``retryable: true`` first, then the
    gateway/overload statuses. So 4xx (client error, a retry won't help) and a
    plain 500 (the platform's to answer for, mirroring the is_external_outage
    boundary) fail fast, while a transient condition the server signals on a
    status this client has no opinion about is honoured.

    Only a retryable ``trace_rate_limit`` makes a 429 temporary. Other 429s,
    including a spent run key budget, stay final even with a retryable flag.

    An httpx transport/timeout error (connect/read/pool timeout, connection
    refused/reset) is transient too — there is no answer to read, and the send
    is safe to repeat: serve appends every fact it receives, and its summary
    fold drops an exact replay by the fact's id and digest, while a span claims
    its id once, so a re-POST of a request that actually landed counts once.
    Non-httpx
    exceptions are not retried (a bug in our own build path shouldn't loop)."""
    if isinstance(exc, httpx.HTTPStatusError):
        if exc.response.status_code == _SHED_STATUS:
            return retry.is_trace_throttle(exc.response)
        return retry.is_retryable(exc.response)
    if retry.proxy_refusal(exc) is not None:
        return False
    return isinstance(exc, (httpx.TimeoutException, httpx.TransportError))


def _may_retry_a_name_resolve(exc: BaseException) -> bool:
    """Whether a failed program-name resolve is worth asking again.

    Wider than the data sends' rule, for two reasons. A failed resolve sends its batch
    without program ids, and a trace whose start went without an id keeps none, so
    giving up early costs more than waiting. And the request is a get-or-create that
    returns one id per name however often it is repeated, so a repeat can never
    allocate twice. So a 429 and a plain 500 are retried here too, with ``Retry-After``
    honoured, while a 4xx refusal is final.
    """
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        return status == _SHED_STATUS or status >= 500 or retry.is_retryable(exc.response)
    if retry.proxy_refusal(exc) is not None:
        return False
    return isinstance(exc, (httpx.TimeoutException, httpx.TransportError))


def _program_name_path(name: str) -> str:
    return "/api/v1/programs/by-name/" + urllib.parse.quote(name, safe="")


def _may_resend_a_minting_post(exc: BaseException) -> bool:
    """The same question as above, asked of a POST that BOTH mints an id and
    creates the record under it — on this contract, only ``POST /api/v1/evals``.

    The data path may re-send almost anything because serve dedups on ingest, so
    a repeat of a request that actually landed collapses into the row already
    there. A mint-and-create POST has no such safety net: the id *is* the
    response, so a re-send that the first attempt already completed produces a
    *second* run, and the caller only ever learns about one of them.

    That narrows what earns a retry to the two answers which say the first
    attempt cannot have landed: the server's own ``retryable``, emitted having
    already failed the work, and a connection that was never established. A
    read timeout or a bare 502/504 is excluded precisely because it looks
    identical whether the server did the work or not.

    **The optimization surface does not need this rule, and the contrast is the
    point.** There, minting has a call of its own
    (``_reserve_optimization_run_id``) whose lost answer costs one unused
    reservation rather than a run, and creation is a ``PUT`` to an id the
    producer already holds. Both are freely retryable, because neither re-send
    can produce a second run. The eval surface mints and creates in one call, so
    it needs this — and it is the last call on the contract that does.
    """
    if isinstance(exc, httpx.HTTPStatusError):
        return retry.signalled_retryable(exc.response)
    return retry.never_left_the_client(exc)


@dataclass
class ExportItem:
    """Item in the export queue."""

    # item_type: "trace", "span", "eval_run", "optimization_progress",
    #            "trace_start", or "trace_finalize"
    item_type: str
    # A trace route's body, sealed when it was queued, or the run a run update reads
    # when its turn comes. pyright can't narrow the union across the if/elif chain in
    # _flush_batch, so each branch cast()s to what its item_type holds.
    data: SealedBody | EvalRunRecord | OptimizationRunRecord
    timestamp: float
    # The program decision the record shares with its trace, which the flush settles
    # and stamps into the body. The program name it may hold never goes on the wire.
    export_context: ExportContext | None = None
    # Each carried span's own decision, in the order the body lists the spans.
    span_export_contexts: tuple[ExportContext, ...] = ()
    # The bytes the process's queue budget holds for this record until it is sent or dropped.
    size: int = 0


def _record_bytes(item: ExportItem) -> int:
    """The memory a queued record holds: its sealed body, measured when it was sealed."""
    measured = getattr(item.data, "retained_bytes", None)
    if isinstance(measured, int):
        return measured + _ITEM_BYTES
    return _UNMEASURED_RECORD_BYTES


def _queue_bytes_limit(config: ExporterConfig) -> int:
    """The config's ``max_queue_bytes``, which a producer's config may leave out.

    Read only as an int: anything else, such as a test double's attribute, gets the
    default rather than a budget of whatever it converts to.
    """
    value = getattr(config, "max_queue_bytes", None)
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return DEFAULT_MAX_QUEUE_BYTES


class _LaneBytes:
    """What one lane holds of the process's queue budget, queued and in flight.

    Its own object, so the finalizer that releases a dropped lane's share needs no
    reference to the lane.
    """

    __slots__ = ("held", "in_flight", "lock")

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.held = 0
        self.in_flight = 0


def _release_lane(budget: queue_budget.QueueBudget, lane_bytes: _LaneBytes, pid: int) -> None:
    """Give back what a lane the program let go of still held, in the process that built it.

    A forked child inherits the finalizer that calls this, but the budget is the
    parent's, and its lock may have been held by a parent thread at the fork.
    """
    if os.getpid() != pid:
        return
    budget.release(lane_bytes.held)
    lane_bytes.held = lane_bytes.in_flight = 0


# The only record the exporter will shed under load, and the reason overflow can
# have a priority at all: a span carries detail about a trace, while every other
# record carries the trace's existence or its outcome. Shedding a span degrades
# what a user sees; shedding a ``trace_finalize`` leaves the trace unterminated
# in the platform with nothing later to close it, and shedding a ``trace_start``
# hides a trace while it runs. So spans queue in a bounded lane that sheds, and
# everything else queues in a lane that only sheds if that one fills too — which
# takes a producer emitting more *traces* than spans.
_SHEDDABLE_ITEM_TYPES = frozenset({"span"})

# The records that settle something a producer recorded: a finished trace, a trace's
# finalize, a finished eval run. Each wakes an idle lane at once, so a
# process that exits without running an exit hook, as a SIGTERM, ``os._exit`` or
# ``Pool.terminate()`` makes it, loses only what it recorded in the last round trip,
# not in the last flush interval. A start is not one of them: it waits for its trace,
# so a trace that finishes within the interval still leaves in one request.
_SETTLING_ITEM_TYPES = frozenset({"trace", "trace_finalize", "eval_run"})

# How many closed optimization runs a lane remembers, to skip progress still queued for them.
_CLOSED_RUNS_KEPT = 1024

# How long a lane holds a trace's start back, waiting for the trace to finish. A
# start sent on its own costs a request of its own, and a start queued with its
# finished trace folds into the trace's body. So the lane holds each start until its
# trace finishes, or until it has run this long, when the start goes out so the
# trace shows while it runs. A trace past it costs at least that long anyway, so
# the request a start of its own costs is small beside it.
_START_HELD_SECONDS = 1.0

# How often a saturated queue may say so. A warning per shed record turns a
# 2,400-record overflow into 2,400 log lines, which buries the one number the
# user needs behind its own volume; the aggregate carries the running count
# instead. The first drop always logs, so the onset is never delayed.
_DROP_LOG_INTERVAL_SECONDS = 5.0
# The longest a recovered request waits to be reported while the lane's other batches
# still send. A lane reports at once when no batch is left in flight.
_RECOVERY_LOG_SECONDS = 5.0


@dataclass(frozen=True)
class ExporterHealth:
    """A snapshot of the export queue, for a caller deciding whether to slow down.

    Time to first drop is ``queue_capacity ÷ (produce rate − drain rate)``, so a
    caller watching ``detail_depth`` climb can see the loss coming and shed at
    the source — where it knows which records matter — instead of reading
    ``dropped`` afterwards and guessing what went missing.
    """

    queue_depth: int
    """Records waiting in both lanes."""

    detail_depth: int
    """Records waiting in the sheddable lane. This is the one that fills."""

    lifecycle_depth: int
    """Records waiting in the lane that sheds last."""

    queue_capacity: int
    """The bound on each lane, from ``max_queue_size``."""

    exported: int
    dropped: int
    errored: int

    queued_bytes: int = 0
    """Memory the lane's queued records hold."""

    in_flight_bytes: int = 0
    """Memory the lane's records hold from being taken to send until the server
    accepts them or the lane drops them, retries included."""

    queue_bytes_capacity: int = DEFAULT_MAX_QUEUE_BYTES
    """The bound on what every lane of the process holds together, queued and in
    flight, from this lane's ``max_queue_bytes``. Spans may use all but an eighth."""

    dropped_by_type: dict[str, int] = field(default_factory=dict)
    """Shed counts keyed by record type, because a shed span and a shed
    ``trace_finalize`` are different events with the same name."""

    dropped_by_reason: dict[str, int] = field(default_factory=dict)
    """Shed counts keyed by why. ``queue_full`` means the producer outran the
    drain and a queue reached ``max_queue_size`` records; ``queue_bytes_full`` means
    the same, with the process's unsent records at ``max_queue_bytes``, and so names
    the other setting; ``server_shed`` means the server asked us to drop it; the two call
    for opposite responses. ``rejected`` means the server refused the records
    for good, with a 4xx other than 429, and a resend would fail the same way.
    ``sender_unavailable`` means this process's sender thread could not start.
    ``shutdown_timeout`` means ``shutdown(timeout)`` ran out of time before the
    server answered for them.

    Carrying a reason at all is OpenTelemetry's idea — their processor counts
    ``drop_items(1, "already_shutdown")`` separately from a queue overflow. See
    LINEAGE.md."""


# How many refused flushes a lane remembers for callers that have not read theirs.
_REFUSED_FLUSHES_KEPT = 64


@dataclass(eq=False)
class _FlushMark:
    """One flush asked for and not yet confirmed."""

    generation: int
    # How many records each queue must have handed to batches to cover it.
    lifecycle: int
    detail: int
    # How many records the lane had shed at enqueue when the flush was asked for.
    shed: int = 0
    # Whether the server refused a record the flush covers, or the lane shed one.
    refused: bool = False


class _LoopState:
    """What one lane keeps on the loop that serves it.

    Built on first use on that loop: an asyncio object belongs to one loop, and a lane
    served by another builds its own.
    """

    def __init__(self, loop: asyncio.AbstractEventLoop, client: httpx.AsyncClient, workers: int) -> None:
        self.loop = loop
        self.client = client
        # Clients an earlier ingest address served, kept open for the batches still
        # sending on them and closed with the lane.
        self.retired: list[httpx.AsyncClient] = []
        self.wake = asyncio.Event()
        self.lane_permits = asyncio.Semaphore(workers)
        # A job is one unit of a batch's sending: one trace's spans, the batch's full
        # traces, one trace's start. Jobs hold a slot from their encoding until their
        # last answer, so at most twice the lane's posts have bodies encoded at once:
        # one set on the wire and one ready behind it.
        self.slot_count = 2 * workers
        self.slots = asyncio.Semaphore(self.slot_count)
        # Jobs created and not yet finished, slot or no slot, except an update waiting
        # for its run's previous one. The lane takes its next records only while this
        # is under the slot count, so records wait in the queue, where they gather into
        # fewer, larger requests, rather than in jobs.
        self.jobs = 0
        # Set whenever a job finishes, so a waiting turn looks again.
        self.progress = asyncio.Event()
        # One turn at a time per lane on this loop.
        self.turn_lock = asyncio.Lock()
        # The batches this loop's turns started and whose sends have not finished, with
        # the queue position of their first record of each queue, their size and the
        # bytes of the process's queue budget they hold.
        self.in_flight: dict[asyncio.Task[bool], tuple[int, int, int, int]] = {}
        # The last update lined up for each eval or optimization run, until it finishes.
        # Batches send side by side, so the next update to the same run waits for it: an
        # older progress update landing after a newer one would move the run backward.
        self.run_tails: dict[str, _RunTicket] = {}

    def follow(self, run: str, progress: bool, batch: asyncio.Task[Any] | None) -> _RunTicket:
        """Line up an update to ``run``, sent by ``batch``, behind the run's last one.

        A progress update takes the place of a progress update still waiting, which
        then sends nothing: each carries everything the run has not had acknowledged,
        so the newer one covers both. A run therefore has at most one progress update
        waiting, however slow the update ahead of it. The replacement's batch takes
        on the replaced record's queue positions, so a flush that covers the replaced
        record waits for the replacement to land.
        """
        tail = self.run_tails.get(run)
        after = None if tail is None else tail.done
        if progress and tail is not None and tail.progress and tail.cut is not None and not tail.started:
            after = tail.after
            tail.cut.set_result(None)
            replaced = self.in_flight.get(tail.batch) if tail.batch is not None else None
            mine = self.in_flight.get(batch) if batch is not None else None
            if replaced is not None and mine is not None and batch is not None:
                self.in_flight[batch] = (min(mine[0], replaced[0]), min(mine[1], replaced[1]), mine[2], mine[3])
        ticket = _RunTicket(
            run=run,
            progress=progress,
            batch=batch,
            after=after,
            done=self.loop.create_future(),
            cut=None if after is None else self.loop.create_future(),
        )
        self.run_tails[run] = ticket
        return ticket

    def finished(self, ticket: _RunTicket) -> None:
        if not ticket.done.done():
            ticket.done.set_result(None)
        if self.run_tails.get(ticket.run) is ticket:
            del self.run_tails[ticket.run]


@dataclass(eq=False)
class _RunTicket:
    """One update's place in its run's line."""

    run: str
    progress: bool
    # The batch that sends the update, as the loop lists it in flight.
    batch: asyncio.Task[Any] | None
    # Completed when the update ahead of this one finishes; None when none is ahead.
    after: asyncio.Future[None] | None
    # Completed when this update finishes, or when a newer one took its place.
    done: asyncio.Future[None]
    # Completed when a newer progress update takes this one's place while it waits.
    cut: asyncio.Future[None] | None
    started: bool = False


@dataclass(frozen=True)
class _Route:
    """Where one batch's requests go and the permits they run under.

    Passed to every send rather than kept on the lane, because one lane can have
    batches in flight on two loops at once: the sender's, and the private loop that
    sends a shut-down lane's leftover. Each batch's requests must take its own loop's
    permits.
    """

    client: httpx.AsyncClient
    # The lane's permits, on the batch's loop.
    lane_permits: asyncio.Semaphore
    # The process's permits when the sender runs the batch, else None.
    process_permits: asyncio.Semaphore | None = None
    # The lane's job slots on the batch's loop, else None for no bound.
    state: _LoopState | None = None
    # Runs an encoding job off the loop: the sender's encoding threads. None encodes
    # on the loop, as a batch sent on a private loop does.
    encoder: Callable[..., Awaitable[Any]] | None = None


class _SyncTransportAdapter(httpx.AsyncBaseTransport):
    """Lets an injected synchronous transport serve the sender's async client.

    A test, or a producer's own harness, may hand the exporter a transport that only
    implements ``handle_request``. The adapter calls it on the sender's loop, which is
    fine for a transport that answers from memory.
    """

    def __init__(self, transport: httpx.BaseTransport) -> None:
        self._transport = transport

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        await request.aread()
        response = self._transport.handle_request(request)
        content = response.read()
        return httpx.Response(response.status_code, headers=response.headers, content=content, request=request)


_T = TypeVar("_T")


def _failed_address(error: BaseException, path: str) -> str | None:
    """The address a failed request to ``path`` went to, when the failure says it may have moved.

    Only a refused connection or a 404 that says the route is missing does. The
    address comes from the request itself rather than the lane's client, which
    another batch may have pointed elsewhere meanwhile.
    """
    if isinstance(error, httpx.HTTPStatusError):
        if not answers_a_missing_route(error.response):
            return None
    elif not isinstance(error, httpx.ConnectError):
        return None
    try:
        url = str(error.request.url.copy_with(query=None, fragment=None))
    except RuntimeError:  # an error raised with no request
        return None
    route = path.split("?", 1)[0]
    return url.removesuffix(route) if url.endswith(route) else None


async def _off_the_loop(ask: Callable[[], _T]) -> _T:
    """Run ``ask``, a blocking lookup, on a daemon thread and await its answer.

    The sender's loop serves every lane, so it never waits on the network outside
    a send. A daemon thread rather than the loop's executor, because an executor
    thread is joined at interpreter exit and a lookup can take its full timeout.
    """
    loop = asyncio.get_running_loop()
    answer: asyncio.Future[_T] = loop.create_future()

    def settle(value: Any, error: BaseException | None) -> None:
        if answer.done():
            return
        if error is not None:
            answer.set_exception(error)
        else:
            answer.set_result(value)

    def run() -> None:
        try:
            value, error = ask(), None
        except BaseException as e:  # noqa: BLE001 — handed to the awaiting coroutine
            value, error = None, e
        try:
            loop.call_soon_threadsafe(settle, value, error)
        except RuntimeError:  # the loop closed while the lookup ran
            pass

    threading.Thread(target=run, name="cmpnd-platform-addresses", daemon=True).start()
    return await answer


class BatchExporter:
    """One lane of the process's sender: the queued records of one endpoint and key.

    The lane holds two bounded queues, the drop accounting and the batch assembly.
    It has no thread. The process's sender (:mod:`cmpnd_ingest.sender`) runs one task
    per lane on its own event loop, drains the lane and sends each batch with an
    async HTTP client, its requests concurrent.

    Spans are buffered until their trace arrives, then sent together.

    Every piece of per-process state is rebuilt by the process that uses it. A forked
    child that touches the lane finds its parent's pid, rebuilds its queues, locks and
    clients, and keeps the parent's objects without freeing them. See
    :mod:`cmpnd_ingest.process_local`.
    """

    def __init__(self, config: ExporterConfig, transport: httpx.BaseTransport | None = None) -> None:
        self._config = config
        # Every route the sender calls is an ingest route, so it sends to the ingest
        # address the platform states for this key. The hosted platform starts on its
        # built-in addresses while it is asked in the background. Another platform is
        # asked when the lane builds its first client, off the caller's thread, and a
        # failed lookup leaves the records queued for the next attempt
        # (`_client_unavailable`). Each batch starts on the address that serves then
        # (`_follow_the_ingest_address`).
        self._endpoints = Endpoints(config.endpoint, config.api_key)
        self._transport = transport
        # Guards the rebuild after a fork. The lane's own, so no other lane, live or
        # long gone, ever shares it.
        self._process_lock = process_local.Lock()
        self._http_timeout = _http_timeout()
        # Resolved now, in the process that builds the exporter, so a forked child
        # inherits the settings and never reads the system proxy configuration.
        network.settings()
        self._pid = os.getpid()
        # Two lanes, one bound each — see _SHEDDABLE_ITEM_TYPES for why the
        # split exists, and _next_item for why the drainer reads them in this
        # order. Both are bounded: an unbounded lifecycle lane would trade a
        # visible drop for an invisible leak.
        self._detail_queue: queue.Queue[ExportItem] = queue.Queue(maxsize=config.max_queue_size)
        self._lifecycle_queue: queue.Queue[ExportItem] = queue.Queue(maxsize=config.max_queue_size)
        # The process's budget for unsent records, and this lane's share of it. A lane
        # the program lets go of gives its share back.
        self._max_queue_bytes = _queue_bytes_limit(config)
        self._budget = queue_budget.current()
        self._bytes = _LaneBytes()
        self._bytes_release = weakref.finalize(self, _release_lane, self._budget, self._bytes, os.getpid())
        self._bytes_release.atexit = False
        self._shutdown = threading.Event()
        # Non-destructive flush: a reader signals the lane's task to drain what is
        # queued without ending it, then waits for confirmation.
        #
        # Generation-counted so concurrent/retried flushes can't satisfy each
        # other: each flush() bumps _flush_requested_gen and waits until the task
        # records a drain that STARTED at-or-after its generation in
        # _flush_completed_gen. A bare shared event would let a retry return True
        # off the previous flush's drain, before its own items were published.
        self._flush_cond = threading.Condition()
        self._flush_requested_gen = 0
        self._flush_completed_gen = 0
        # Each flush asked for and not yet confirmed: its generation, how many records
        # each queue must have handed to batches to cover it, and whether the server
        # refused one of them (under _flush_cond).
        self._flush_marks: list[_FlushMark] = []
        # The confirmed flushes the server refused a record of, newest last, until
        # their callers read them (under _flush_cond). Bounded: a caller that gave up
        # waiting never reads its own.
        self._flush_refused: collections.deque[int] = collections.deque(maxlen=_REFUSED_FLUSHES_KEPT)
        # Records shed at enqueue, which never reach a queue a flush counts (under
        # _stats_lock), and the count the last flush asked for saw (under _flush_cond).
        # A flush is False when the lane shed a record since the flush before it.
        self._shed_count = 0
        self._shed_at_last_mark = 0

        # Whether this lane sends. `start()` sets it, and the process's sender then
        # starts on the first record. A lane nobody started only queues, which is
        # what a test of the queue wants.
        self._started = False
        self._closed = False
        # The sender this lane is attached to, so an enqueue checks it without a lookup.
        self._attached: process_sender.Sender | None = None
        # Set by an enqueue that filled a batch or settled a record, cleared by the lane's task.
        self._wake_sent = False
        # Set by an enqueue that queued a settling record, cleared when a batch takes.
        self._settling_queued = False
        # The optimization runs this lane closed most recently, oldest first. Their queued
        # progress is never sent. Progress is queued before its run closes, so a run's
        # progress has long left the queue by the time _CLOSED_RUNS_KEPT more runs close.
        self._closed_runs: collections.OrderedDict[str, None] = collections.OrderedDict()
        self._closed_runs_lock = threading.Lock()
        # Whether the lane reported at exit what it could not send, so no hook repeats it.
        self._reported_at_exit = False
        # The traces whose start the lane took and whose finished body or finalize it
        # has not. A trace in here always settles: its terminal record is never shed
        # without one that settles it. Bounded by the traces running at once.
        self._open_starts: set[str] = set()
        # The starts the lane holds back for their traces (_START_HELD_SECONDS), with
        # when each was recorded. They hold their bytes and count as queued.
        self._held_starts: dict[str, tuple[ExportItem, float]] = {}
        self._open_starts_lock = threading.Lock()
        # Whether the sender holds this lane strongly, as it does while the lane holds
        # records (sender.Sender.hold).
        self._held_by_sender = False
        # The async client, wake event, permits and job slots of the loop that last
        # served this lane. They belong to that loop: a lane served by another loop
        # builds its own.
        self._loop_state: _LoopState | None = None
        # Whether the lane said its client could not be built, since one last built.
        self._client_failure_reported = False
        # How many records each queue has handed to batches: lifecycle, then detail.
        self._taken = [0, 0]
        # Held while records leave the queues and _taken counts them, and while a
        # flush reads both, so a flush never sees a record in neither or in both.
        self._take_lock = threading.Lock()

        # Synchronous client for the blocking start round-trips, which run on the
        # caller's thread. Built on first use, so an unconfigured exporter never
        # opens a socket. httpx.Client is safe to share across threads.
        self._sync_client: httpx.Client | None = None
        # Clients left behind when the ingest address moved; shutdown closes them.
        self._retired_sync_clients: list[httpx.Client] = []
        self._sync_client_lock = threading.Lock()

        # Stats (guarded by _stats_lock)
        self._exported_count = 0
        self._dropped_count = 0
        self._error_count = 0
        # What the wire actually answered, so a failed export is diagnosable
        # past a bare error count: the distribution of non-2xx statuses seen, a
        # sample of the last error body, and how many transient answers the
        # retry budget rode through to keep the run alive.
        self._observed_statuses: dict[int, int] = {}
        self._last_error_body = ""
        self._transient_ridden = 0
        # The sender loop's requests that recovered and no line has reported yet.
        self._recoveries = retry.Recoveries()
        # The operator's message while the platform answers scheduled downtime,
        # so the exporter logs the downtime once and its end once.
        self._downtime_message: str | None = None
        # What was shed and why, so "the queue was full" is actionable. Both are
        # keyed breakdowns of _dropped_count, which stays the total.
        self._dropped_by_type: dict[str, int] = {}
        self._dropped_by_reason: dict[str, int] = {}
        self._first_drop_at: float | None = None
        self._last_drop_log_at = 0.0
        # The total the standing log line already accounts for, so a summary is
        # never repeated over a count nobody added to.
        self._dropped_at_last_log = 0
        # A failed send logs at once when none has for a window, and is otherwise counted
        # here until the next line reports the count: an outage fails every request.
        self._failure_logged_at: float | None = None
        self._failures_unlogged = 0
        self._stats_lock = threading.Lock()

        # The program ids serve gave for the names traces declare. A forked child
        # keeps the answers: see _own_process.
        self._program_names = program_names.ProgramNames()

        # Which attachment to the sender this lane's task serves; the sender advances it.
        self._serve_epoch = 0

    # ------------------------------------------------------------------
    # The process that owns this lane
    # ------------------------------------------------------------------

    def _own_process(self) -> None:
        """Rebuild this lane's per-process state if a fork made this a new process.

        Called first on every entry point, and cheap when nothing forked: one pid
        comparison. The rebuild runs under the lane's process lock, which a forked
        child rebuilds for itself, so two threads of a new child rebuild once.
        """
        if self._pid == os.getpid():
            return
        with self._process_lock:
            if self._pid != os.getpid():
                self._rebuild_for_this_process()

    def _rebuild_for_this_process(self) -> None:
        """Give a forked child state of its own, and keep its parent's unfreed.

        The queued records are the parent's to send, and sending them from both
        processes would duplicate every trace, so the child starts empty. The
        clients and the event loop's objects are the parent's too. Closing a client
        here would shut a socket the parent is mid-request on, and freeing one frees
        its TLS context, which is unsafe before an exec, so the child keeps them in
        :mod:`cmpnd_ingest.process_local` and builds its own on first use. A lock
        another thread held at the fork stays held for ever in the child, so every
        lock is new. The parent's locks are dropped: freeing a lock releases nothing
        the parent uses.

        The counters start at zero: they describe what this process sent.

        The recipe is OpenTelemetry's ``BatchProcessor._at_fork_reinit``, applied to
        more state and run lazily rather than from a fork hook. See LINEAGE.md.
        """
        process_local.keep(self._detail_queue, self._lifecycle_queue, self._sync_client, self._loop_state)
        self._detail_queue = queue.Queue(maxsize=self._config.max_queue_size)
        self._lifecycle_queue = queue.Queue(maxsize=self._config.max_queue_size)
        # The parent's records are the parent's, and so is the budget they hold.
        self._bytes_release.detach()
        self._budget = queue_budget.current()
        self._bytes = _LaneBytes()
        self._bytes_release = weakref.finalize(self, _release_lane, self._budget, self._bytes, os.getpid())
        self._bytes_release.atexit = False
        self._shutdown = threading.Event()
        self._flush_cond = threading.Condition()
        self._flush_requested_gen = 0
        self._flush_completed_gen = 0
        self._flush_marks = []
        self._flush_refused = collections.deque(maxlen=_REFUSED_FLUSHES_KEPT)
        self._shed_count = 0
        self._shed_at_last_mark = 0
        self._wake_sent = False
        self._settling_queued = False
        self._open_starts = set()
        self._held_starts = {}
        self._open_starts_lock = threading.Lock()
        self._closed_runs_lock = threading.Lock()
        self._held_by_sender = False
        self._attached = None
        self._loop_state = None
        self._client_failure_reported = False
        self._taken = [0, 0]
        self._take_lock = threading.Lock()
        self._sync_client = None
        self._retired_sync_clients = []
        self._sync_client_lock = threading.Lock()
        self._stats_lock = threading.Lock()
        self._exported_count = self._dropped_count = self._error_count = 0
        self._observed_statuses = {}
        self._last_error_body = ""
        self._transient_ridden = 0
        # The sender loop's requests that recovered and no line has reported yet.
        self._recoveries = retry.Recoveries()
        self._downtime_message = None
        self._dropped_by_type = {}
        self._dropped_by_reason = {}
        self._first_drop_at = None
        self._last_drop_log_at = 0.0
        self._dropped_at_last_log = 0
        self._failure_logged_at = None
        self._failures_unlogged = 0
        # The resolved program names stay: the ids are still right in the child.
        self._program_names = self._program_names.copy()
        self._pid = os.getpid()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Let this lane send. The process's sender thread starts on the first record."""
        self._own_process()
        self._started = True
        self._closed = False
        self._shutdown.clear()
        if self._detail_queue.qsize() or self._lifecycle_queue.qsize():
            process_sender.current().attach(self)
        logger.debug("Exporter started")

    def _ensure_sending(self) -> bool:
        """Attach to this process's sender, starting its thread if needed. Never waits.

        True when the sender serves the lane or its thread is starting.
        """
        attached = self._attached
        if attached is not None and attached.pid == self._pid and attached.serving:
            return True
        sender = process_sender.current()
        if not sender.attach(self):
            return False
        self._attached = sender
        return True

    def shutdown(self, timeout: float = 5.0) -> None:
        """Send what is queued within ``timeout``, then stop this lane.

        Shutdown is signalled first, so the final drain makes no retries and a send
        already waiting out a backoff stops: a shutdown must not be delayed by a
        retry budget. That is also how a caller bounds a synchronous send, by
        shutting the exporter down from another thread. A lane whose sender is not
        running (it never recorded, or its thread could not start) sends what it
        holds from a helper thread. ``timeout`` bounds the whole shutdown, and a
        record it could not send in time counts as dropped (``shutdown_timeout``),
        including one still in flight on the sender, whose send is cancelled before
        this returns.
        """
        self._own_process()
        deadline = time.monotonic() + timeout
        self._shutdown.set()
        if self._started and not self._closed:
            sender = process_sender.existing()
            if sender is not None and sender.serving and self in sender._lanes:
                self.flush(timeout=timeout)
        self._closed = True
        leftover = self._drain_pending()
        if leftover and self._started:
            self._flush_batch(leftover, timeout=max(0.0, deadline - time.monotonic()))
        # Sent, or dropped and counted: either way the queue no longer holds them.
        self._release_bytes(sum(item.size for item in leftover), in_flight=False)
        self._cancel_in_flight()

        # Last word on what was lost, since the periodic line can be up to a
        # window out of date and this is the final chance to say it.
        self.log_drop_summary()
        self._log_unlogged_failures()
        self._log_recoveries()

        sender = process_sender.existing()
        if sender is not None:
            sender.detach(self)
            sender.wake(self)
        self._attached = None
        self._close_loop_client()

        # The synchronous routes have their own client (see ``_sync_http_client``), and it
        # is the ONLY one a producer that never starts the background loop ever opens — so
        # closing the async client alone leaves a live connection pool behind for exactly
        # the callers whose whole interaction with this exporter was one blocking write.
        # Under the lock, because a concurrent synchronous send may be constructing it.
        with self._sync_client_lock:
            if self._sync_client is not None:
                self._sync_client.close()
                self._sync_client = None
            for retired in self._retired_sync_clients:
                retired.close()
            self._retired_sync_clients.clear()

        logger.debug(
            f"Exporter shutdown. Exported: {self._exported_count}, "
            f"Dropped: {self._dropped_count}, Errors: {self._error_count}"
        )

    def _close_loop_client(self) -> None:
        state = self._loop_state
        self._loop_state = None
        if state is None:
            return
        loop = state.loop
        if loop.is_closed():
            return
        for client in [state.client, *state.retired]:
            try:
                asyncio.run_coroutine_threadsafe(client.aclose(), loop)
            except RuntimeError:  # the loop stopped during interpreter shutdown
                pass

    def _cancel_in_flight(self) -> None:
        """Cancel the batches a shutdown's timeout overtook, and wait for their count.

        Each cancelled batch counts the records it had not accounted for as
        ``shutdown_timeout`` and releases its bytes (``_batch_finished``). The wait is
        ``_CANCEL_GRACE_SECONDS``, so a record the server accepted as the timeout
        passed counts as exported, and the caller reads final counts.
        """
        state = self._loop_state
        if state is None or not state.in_flight:
            return
        settled = threading.Event()

        def cancel() -> None:
            tasks = list(state.in_flight)
            if not tasks:
                settled.set()
                return
            for task in tasks:
                task.cancel()

            async def wait() -> None:
                await asyncio.wait(tasks)
                settled.set()

            state.loop.create_task(wait())

        try:
            state.loop.call_soon_threadsafe(cancel)
        except RuntimeError:  # the loop closed, so nothing it ran is still sending
            return
        settled.wait(_CANCEL_GRACE_SECONDS)

    def flush(self, timeout: float = 5.0) -> bool:
        """Publish everything currently queued without stopping the lane.

        Wakes the lane's task and waits up to ``timeout`` seconds for it to report a
        drain that began after this call. Later records still publish. Returns
        ``True`` when the server accepted every record the drain covers in time, and
        ``False`` when one timed out, was refused or was dropped, or this lane cannot
        send (it was never started, or its sender cannot run).
        """
        target = self._request_flush()
        return target is not None and self._await_flush(target, time.monotonic() + timeout)

    def _has_pending(self) -> bool:
        """True while records wait in a queue or a batch of them is still sending."""
        state = self._loop_state
        return bool(
            self._lifecycle_queue.qsize()
            or self._detail_queue.qsize()
            or self._held_starts
            or (state is not None and state.in_flight)
        )

    def _request_flush(self) -> int | None:
        """Ask the lane's task for a drain, and return the generation that confirms it.

        None when this lane cannot send: it was never started, it is closed, or its
        sender cannot run.
        """
        self._own_process()
        if not self._started or self._closed:
            return None
        if not self._ensure_sending():
            return None
        target = self._mark_flush()
        process_sender.current().wake(self)
        return target

    def _mark_flush(self) -> int:
        """Record a flush of every record queued now, and return its generation.

        Each queue's depth and the count it has handed out are read under the take
        lock, so a record the sender takes meanwhile is counted in one or the other,
        never both. A record counted twice would put the mark past anything the lane
        will hand out until more is queued.

        The flush lock is held from the count to the mark's publication, so a batch
        the mark covers cannot charge its refusal in between and miss the mark.
        ``_charge_refusal`` takes the same lock. The take lock nests inside it and
        nothing takes them the other way round.

        A record shed at enqueue reaches no queue, so the mark also records how many
        the lane has shed. The flush is refused when that count moved since the flush
        before it, or moves before this one is confirmed.
        """
        # A flush covers every start the lane holds back, so they are queued first.
        self._release_starts()
        with self._flush_cond:
            with self._take_lock:
                lifecycle = self._taken[0] + self._lifecycle_queue.qsize()
                detail = self._taken[1] + self._detail_queue.qsize()
            shed = self._shed_count
            shed_since_last = shed != self._shed_at_last_mark
            self._shed_at_last_mark = shed
            self._flush_requested_gen += 1
            target = self._flush_requested_gen
            self._flush_marks.append(_FlushMark(target, lifecycle, detail, shed, refused=shed_since_last))
        return target

    def _await_flush(self, target: int, deadline: float) -> bool:
        """Wait until the drain that confirms ``target`` is done, or ``deadline`` passes.

        True only when the server accepted every record the flush covers.
        """
        with self._flush_cond:
            while self._flush_completed_gen < target:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._flush_cond.wait(timeout=remaining)
            if target in self._flush_refused:
                self._flush_refused.remove(target)
                return False
            return True

    def export_trace(self, trace: CompletedTrace) -> None:
        """Queue a whole trace for export (non-blocking).

        When the budget has no room for the whole body but the lane took the trace's
        start, a finalize takes its place: the trace settles with its outcome and none
        of its spans, rather than reading in progress with nothing to close it.
        """
        # Before the held starts: a fork can leave their lock held in the child.
        self._own_process()
        trace_id = str(trace.trace_id)
        self._release_starts(trace_id=trace_id)
        admitted = self._enqueue(
            ExportItem(
                "trace",
                SealedBody(completed_trace_body(trace)),
                time.time(),
                trace.export_context,
                tuple(span.export_context for span in trace.spans),
            )
        )
        if self._settle_start(trace_id) and not admitted:
            self._enqueue(
                ExportItem(
                    "trace_finalize",
                    SealedBody(trace_finalize_body(trace)),
                    time.time(),
                    trace.export_context,
                ),
                settles_a_start=True,
            )

    def export_span(self, span: ClosedSpan) -> None:
        """Queue a span for export (non-blocking)."""
        self._enqueue(ExportItem("span", SealedBody(span_body(span)), time.time(), span.export_context))

    def export_eval_start(self, eval_run: EvalRunRecord) -> str:
        """Create the "running" eval record server-side and return the
        server-assigned ``eval_run_id``.

        Synchronous and blocking, mirroring ``export_optimization_start``: the
        id must exist before the first eval trace ships. The SDK sends the
        ``"new"`` sentinel and adopts whatever the server returns. (In the
        deploy Lambda a different exporter impl — deploy's TraceCollector —
        implements this method, and deploy mints there.)
        """
        return self._post_start_sync("/api/v1/evals", eval_run.to_start_dict(), id_field="eval_run_id")

    def export_eval_run(self, eval_run: EvalRunRecord) -> None:
        """Queue an eval-run completion for export (non-blocking).

        This is the completion half of the start/complete split — it
        PATCHes the running record (created by export_eval_start) with results.
        Async is fine; no id is needed back.
        """
        self._enqueue(ExportItem("eval_run", eval_run, time.time()))

    def export_trace_start(self, trace: TraceStart) -> None:
        """Queue a trace start for export (non-blocking)."""
        self._own_process()
        trace_id = str(trace.trace_id)
        self._enqueue(
            ExportItem("trace_start", SealedBody(trace_start_body(trace)), time.time(), trace.export_context),
            hold_start=trace_id,
        )

    def export_trace_finalize(self, trace: CompletedTrace) -> None:
        """Queue a trace finalization for export (non-blocking).

        A finalize whose start the lane took is queued even past the budget, as the
        trace would otherwise read in progress for good. It is small, and only a trace
        still running can need one, so the budget stays bounded however long an
        outage lasts.
        """
        self._own_process()
        trace_id = str(trace.trace_id)
        self._release_starts(trace_id=trace_id)
        self._enqueue(
            ExportItem("trace_finalize", SealedBody(trace_finalize_body(trace)), time.time(), trace.export_context),
            settles_a_start=self._settle_start(trace_id),
        )

    def _release_starts(self, *, trace_id: str | None = None, older_than: float | None = None) -> None:
        """Queue the starts the lane holds back: one trace's, those held longer than
        ``older_than`` seconds, or, with neither, all of them.

        A released start is queued behind what is already queued, so a flush marked
        after the release covers it. A start moves from the held map to the queue
        under the lock, and a release of all of them always takes it, so a flush or
        shutdown waits for a start another thread is moving rather than finding it in
        neither place.
        """
        releasing_all = trace_id is None and older_than is None
        if not self._held_starts and not releasing_all:
            return
        now = time.monotonic()
        refused: list[ExportItem] = []
        with self._open_starts_lock:
            if trace_id is not None:
                found = self._held_starts.pop(trace_id, None)
                released = [found[0]] if found is not None else []
            else:
                keys = [
                    key
                    for key, (_, held_at) in self._held_starts.items()
                    if older_than is None or now - held_at >= older_than
                ]
                released = [self._held_starts.pop(key)[0] for key in keys]
            for item in released:
                try:
                    self._lifecycle_queue.put_nowait(item)
                except queue.Full:
                    refused.append(item)
        for item in refused:
            self._release_bytes(item.size, in_flight=False)
            self._record_drop(item.item_type, "queue_full", shed=True)

    def _next_start_check(self) -> float:
        """Seconds until the lane's task should look at its held starts again.

        The earliest held start's deadline, or with none held the hold itself, so a
        start held while the task sleeps leaves within twice the hold rather than at
        the flush interval.
        """
        hold = self._start_hold_seconds()
        with self._open_starts_lock:
            earliest = min((held_at for _, held_at in self._held_starts.values()), default=None)
        if earliest is None:
            return hold
        return max(0.0, earliest + hold - time.monotonic())

    def _start_hold_seconds(self) -> float:
        # Floored as the lane's wait is, so a zero interval never spins the sender's loop.
        return max(0.01, min(_START_HELD_SECONDS, float(self._config.flush_interval_seconds)))

    def _settle_start(self, trace_id: str) -> bool:
        """Forget a trace's start now that its terminal record is here. True if the lane took it."""
        with self._open_starts_lock:
            if trace_id in self._open_starts:
                self._open_starts.discard(trace_id)
                return True
            return False

    def export_optimization_start(self, optimization_run: OptimizationRunRecord) -> str:
        """Create the optimization record server-side and return the
        server-assigned ``optimization_run_id``.

        **Two calls, and that is the whole design.** First reserve an
        id; then ``PUT`` the record to it. Splitting them is what makes the
        creating write idempotent: while one call did both, the id *was* the
        response, so a lost response left this method unable to learn what had
        been minted, and a retry produced a second run nobody would ever address.
        Now a lost reserve answer costs one unused reservation and a lost ``PUT``
        answer is simply re-sent.

        Synchronous and blocking: the id must exist before the first trace ships,
        since every in-flight trace is stamped with it. The SDK does not mint —
        it asks serve and adopts what comes back, staying agnostic to the id's
        shape. It fails loud rather than falling back to a locally-minted id,
        which serve would refuse anyway: an id it did not mint for your org has
        no reservation behind it. (In the deploy Lambda a different exporter impl
        — deploy's TraceCollector — implements this method, and deploy mints
        there.)

        It also serves the tracker's never-started terminal path, where the
        record being written is a finished run rather than a starting one. That
        works without a special case precisely because the two calls carry no
        assumption about the run's state: reserve names it, the ``PUT`` says
        what it is.
        """
        run_id = self._reserve_optimization_run_id(optimization_run.optimizer_type)
        self.export_optimization_run(optimization_run, run_id=run_id)
        return run_id

    def export_optimization_run(self, optimization_run: OptimizationRunRecord, run_id: str | None = None) -> None:
        """Write a whole run record to a run id **the caller already holds**. Blocking.

        The creating write of reserve-then-create, without the reserve — which is what a
        producer that was *handed* its id needs, and the only shape available to one
        holding a run-scoped credential: that credential is **403** on ``POST
        /api/v1/optimizations/reserve``, deliberately, so that a credential cannot mint
        its own successor. ``export_optimization_start`` is this call with a reserve in
        front of it, for a producer that has an org-authenticated key and no id yet; both
        exist, and neither replaces the other.

        It serves the terminal write too, and not by accident: serve runs the same
        statement for both (upsert the run row, delete and re-insert its children, in one
        transaction), so "create" and "the final record" are one verb on this contract.
        Which one a given call is, is a fact about the body, not about the route.

        ``run_id`` defaults to the record's own ``optimization_run_id``, so a producer
        that already stamped it does not repeat itself. Either way the id reaching the
        path is stamped into the body, so the row addressed and the row described cannot
        disagree.

        Blocking, like the started path, because the run must exist before anything that
        references it ships, and because a failure here belongs to the caller: this write
        is the one that decides whether the run is recorded at all. It is freely
        retryable — the write is an upsert keyed on the run id — and it rides the same
        backoff budget as every other send.
        """
        resolved = run_id if run_id is not None else optimization_run.optimization_run_id
        if not resolved:
            raise RuntimeError("cannot write an optimization run without a run id: reserve one, or pass the one held")
        payload = optimization_run.to_api_dict()
        payload["optimization_run_id"] = resolved
        path = f"/api/v1/optimizations/{resolved}"
        if "record_rows" not in payload:
            self._put_run_sync(path, payload)
            return
        # A settle of a streamed record. serve answers 409 with the rows it holds when
        # it holds fewer than the settle states, which only rows it refused or lost
        # explain; the settle then states serve's count, once.
        try:
            self._send_json_retrying(self._sync_http_client(), "PUT", path, payload)
        except httpx.HTTPStatusError as e:
            expected = expected_sequence(e.response) if e.response.status_code == 409 else None
            if expected is None:
                raise RuntimeError(f"failed to write the run via {path}: {e}") from e
            logger.error(
                "cmpnd: serve holds %d of run %s's record rows, not %s; settling with serve's count",
                expected,
                resolved,
                payload["record_rows"],
            )
            payload["record_rows"] = expected
            self._put_run_sync(path, payload)
        except Exception as e:
            raise RuntimeError(f"failed to write the run via {path}: {e}") from e

    def open_optimization_record(self, optimization_run_id: str, *, attempt: int, next_sequence: int) -> RecordStream:
        """Open the stream a run's record rows go to, from ``next_sequence`` under ``attempt``.

        A fresh run's record is attempt 0 from sequence 0. A run that continues a
        checkpoint takes both from ``begin_optimization_record_attempt``. Each piece
        rides the transport's retry budget on the transport's own client.
        """
        if not optimization_run_id:
            raise RuntimeError("cannot stream a run record without a run id: pass the one this run holds")
        path = f"/api/v1/optimizations/{optimization_run_id}/iterations"

        def post(record_attempt: int, sequence: int, rows: list[dict[str, Any]]) -> int:
            response = self._send_json_retrying(
                self._sync_http_client(),
                "POST",
                path,
                {"attempt": record_attempt, "sequence": sequence, "iterations": rows},
            )
            try:
                answered = response.json().get("next_sequence")
            except (ValueError, AttributeError):
                answered = None
            if isinstance(answered, bool) or not isinstance(answered, int):
                # A 2xx is serve holding the piece; an answer that states no sequence
                # says no more than that.
                return sequence + len(rows)
            return answered

        return RecordStream(post, attempt=attempt, next_sequence=next_sequence)

    def begin_optimization_record_attempt(self, optimization_run_id: str, record_rows: int) -> tuple[int, int]:
        """Begin a new attempt at a run's record, for a run that continues a checkpoint. Blocking.

        Serve rewinds the record to the ``record_rows`` rows the checkpoint covers, hands
        the record to a new attempt, and refuses every later piece and settle of the
        attempts before it. Returns ``(attempt, next_sequence)``, the values the run's
        record stream starts from. Raises when serve refuses or cannot be reached.
        """
        if not optimization_run_id:
            raise RuntimeError("cannot begin a record attempt without a run id: pass the one this run holds")
        if record_rows < 0:
            raise ValueError(f"record_rows must be a non-negative count of record rows, got {record_rows}")
        response = self._send_json_retrying(
            self._sync_http_client(),
            "POST",
            f"/api/v1/optimizations/{optimization_run_id}/record-attempts",
            {"record_rows": int(record_rows)},
        )
        body = response.json()
        return int(body["attempt"]), int(body["next_sequence"])

    def _reserve_optimization_run_id(self, optimizer_type: str | None = None) -> str:
        """Ask serve for a fresh optimization run id. Blocking.

        **Retried on anything the export path would retry**, unlike the eval
        start's narrow rule — and the difference is not a relaxation, it is the
        point of the split. Reserve writes only a reservation, so a re-send whose
        first attempt actually landed leaves behind an id nobody uses: no run, no
        page, no sweep. There is nothing here for a duplicate to corrupt, so
        there is no reason to refuse a retry on a read timeout or a bare 502 —
        the two answers that cannot say whether the server acted.
        """
        client = self._sync_http_client()
        body: dict[str, Any] = {}
        if optimizer_type:
            body["optimizer_type"] = optimizer_type
        try:
            response = self._send_json_retrying(client, "POST", "/api/v1/optimizations/reserve", body)
        except Exception as e:
            # RuntimeError whatever the cause, matching this path's documented
            # failure: a run start either yields an id or fails loud, and a caller
            # should not have to know which layer said no.
            raise RuntimeError(f"failed to reserve an optimization run id: {e}") from e
        assigned = response.json().get("optimization_run_id")
        if not assigned:
            raise RuntimeError(f"reserve response missing optimization_run_id: {response.text}")
        return str(assigned)

    def _put_run_sync(self, path: str, payload: dict[str, Any]) -> None:
        """PUT a whole run record to an id we already hold. Blocking.

        Freely retryable: the write is an upsert keyed on the run id, so a
        re-send converges on the row already there rather than adding a second.
        This is the same guarantee the async completion PUT relies on; it is
        spelled out here because this one runs on the caller's thread, where a
        failure propagates into the optimizer rather than into a log line.
        """
        try:
            self._send_json_retrying(self._sync_http_client(), "PUT", path, payload)
        except Exception as e:
            raise RuntimeError(f"failed to write the run via {path}: {e}") from e

    def _sync_http_client(self) -> httpx.Client:
        self._own_process()
        with self._sync_client_lock:
            if self._sync_client is not None:
                try:
                    ingest = self._endpoints.addresses().ingest
                except Exception:  # noqa: BLE001 — keep the address that serves
                    ingest = None
                if ingest is not None and str(self._sync_client.base_url).rstrip("/") != ingest:
                    # A call already sending on the old client keeps it and finishes there.
                    self._retired_sync_clients.append(self._sync_client)
                    self._sync_client = None
            if self._sync_client is None:
                self._sync_client = httpx.Client(**self._client_kwargs())
            return self._sync_client

    def _post_start_sync(self, path: str, payload: dict[str, Any], *, id_field: str) -> str:
        """POST a mint-and-create start record synchronously and return the
        server-assigned id. The eval start is the only caller left.

        **The server mints the id here** — the payload carries the "new"
        sentinel — so this POST is not idempotent and what it may re-send is
        narrower than the data path's. Two answers earn a retry, and only two:
        the server's own ``retryable``, which is it saying the write did not
        land, and a connection that was never established, which carried
        nothing to it. A bare 502/504 does not: that comes from a hop with no
        idea whether the server processed the request, and re-sending on the
        guess is how one run start becomes two runs.

        Within that narrowing it rides the full budget, because the window this
        exists to survive outlasts a couple of courtesy attempts. There is no
        local-id fallback by design: a run that cannot be started fails loud.

        The optimization start left this method for reserve-then-PUT —
        the shape that removes the narrowing instead of living with it. This one
        keeps it until the eval surface makes the same move.
        """
        client = self._sync_http_client()
        tally = retry.TransientTally()
        while True:
            try:
                response = _send_json(client, "POST", path, payload)
                response.raise_for_status()
                assigned = response.json().get(id_field)
                if not assigned:
                    raise RuntimeError(f"{path} response missing {id_field}: {response.text}")
                if tally.count:
                    self._note_ridden_through(tally.count)
                    logger.warning(
                        "cmpnd: rode through %s to start a run via %s", tally.describe(time.monotonic()), path
                    )
                return str(assigned)
            except Exception as e:
                resp = e.response if isinstance(e, httpx.HTTPStatusError) else None
                if resp is not None:
                    self._note_status(resp)
                if not _may_resend_a_minting_post(e):
                    # RuntimeError whatever the cause, because that is this
                    # method's documented failure: a run start either yields an
                    # id or fails loud, and a caller should not have to know
                    # which layer said no.
                    raise RuntimeError(f"failed to start run via {path}: {e}") from e
                tally.record(
                    str(resp.status_code) if resp is not None else type(e).__name__,
                    at=time.monotonic(),
                    sample=str(e),
                )
                now = time.monotonic()
                if tally.exhausted(now) or not self._wait_before_retry(retry.delay_for(tally.count - 1, resp)):
                    self._note_ridden_through(tally.count)
                    raise RuntimeError(f"failed to start run via {path}: gave up after {tally.describe(now)}") from e

    def export_optimization_progress(self, optimization_run: OptimizationRunRecord) -> None:
        """Queue an optimization progress update for export (non-blocking).

        This sends a lightweight PATCH request to update progress metrics. A run that
        closed takes no more progress, so its update is skipped here; the sender skips
        one queued before the run closed.
        """
        self._own_process()
        if str(optimization_run.optimization_run_id) in self._closed_runs:
            return
        self._enqueue(ExportItem("optimization_progress", optimization_run, time.time()))

    def export_optimization_complete(self, optimization_run: OptimizationRunRecord) -> None:
        """Write a run's closing record to serve before returning. Blocking.

        The closing record never waits in the send queue, where a full byte budget would
        drop it and leave the run open on serve. Progress still queued for the run is not
        sent after it, because serve refuses progress on a closed run. Raises when the
        write fails, so the caller can say the run stays open.
        """
        self._own_process()
        run_id = str(optimization_run.optimization_run_id or "")
        if run_id:
            self._close_run(run_id)
        try:
            self.export_optimization_run(optimization_run)
        except BaseException:
            # The run stays open on serve, so a run resumed from its checkpoint sends progress again.
            with self._closed_runs_lock:
                self._closed_runs.pop(run_id, None)
            raise

    def _close_run(self, run_id: str) -> None:
        """Remember that run_id takes no more progress, so none is queued or sent.

        The caller's thread closes a run it settles, and the sender's loop one serve says
        settled, so the two writers share a lock. A fork rebuilds the lock, so a caller
        runs ``_own_process`` before it comes here; the sender's loop is this process's
        own, built after that rebuild.
        """
        with self._closed_runs_lock:
            self._closed_runs[run_id] = None
            while len(self._closed_runs) > _CLOSED_RUNS_KEPT:
                self._closed_runs.popitem(last=False)

    def _enqueue(self, item: ExportItem, *, settles_a_start: bool = False, hold_start: str | None = None) -> bool:
        """Queue a record in its lane, shedding only what is safe to shed. True if queued.

        The caller's whole cost: a pid check, a non-blocking put, and once per batch
        or settled record a wake for the sender's loop. It never raises. A full queue
        counts a drop, named ``sender_unavailable`` when the sender could not start
        and so nothing drains the queue. A record that ``settles_a_start`` the lane
        took is held past the byte budget, so the trace it ends is never left open.
        A start (``hold_start``, its trace id) is held back for its trace instead of
        queued (``_START_HELD_SECONDS``).
        """
        self._own_process()
        if self._closed:
            # Queued, it would attach the lane to the sender again and hold its budget
            # for good, as nothing drains a shut-down lane.
            self._record_drop(item.item_type, "shutdown")
            return False
        sheddable = item.item_type in _SHEDDABLE_ITEM_TYPES
        lane = self._detail_queue if sheddable else self._lifecycle_queue
        sending = self._ensure_sending() if self._started else True
        size = item.size = _record_bytes(item)
        limit = self._max_queue_bytes
        if sheddable:
            limit -= limit // _LIFECYCLE_SHARE
        if settles_a_start:
            limit = sys.maxsize
        if not self._budget.hold(size, limit):
            self._record_drop(item.item_type, "queue_bytes_full" if sending else "sender_unavailable", shed=True)
            return False
        lane_bytes = self._bytes
        with lane_bytes.lock:
            lane_bytes.held += size
        if hold_start is not None:
            with self._open_starts_lock:
                self._held_starts[hold_start] = (item, time.monotonic())
                self._open_starts.add(hold_start)
            if self._closed:
                # As for a queued record below: a shutdown that ran since the check
                # above has drained, so this drop releases the held start.
                self._drop_stranded()
                return False
            attached = self._attached
            if attached is not None and not self._held_by_sender:
                attached.hold(self)
            return True
        try:
            lane.put_nowait(item)
        except queue.Full:
            self._release_bytes(size, in_flight=False)
            self._record_drop(item.item_type, "queue_full" if sending else "sender_unavailable", shed=True)
            return False
        if self._closed:
            # A shutdown ran between the check above and the put. It closes the lane
            # before its final drain, so the drain either took this record or ran first,
            # and then nothing will: this drop takes what is left.
            self._drop_stranded()
            return False
        settling = item.item_type in _SETTLING_ITEM_TYPES
        if settling:
            self._settling_queued = True
        # After the put. A sender letting go of the lane clears the flag before it looks
        # for records, so a flag still set here means it will see this one.
        attached = self._attached
        if attached is not None and not self._held_by_sender:
            attached.hold(self)
        if self._started and not self._wake_sent and (settling or len(lane.queue) >= self._config.batch_size):
            self._wake_sent = True
            process_sender.current().wake(self)
        return True

    # ------------------------------------------------------------------
    # Drop accounting and queue health
    # ------------------------------------------------------------------

    def _release_bytes(self, size: int, *, in_flight: bool) -> None:
        """Give back the budget records held, once they are sent or dropped."""
        if size <= 0:
            return
        lane_bytes = self._bytes
        with lane_bytes.lock:
            lane_bytes.held = max(0, lane_bytes.held - size)
            if in_flight:
                lane_bytes.in_flight = max(0, lane_bytes.in_flight - size)
        self._budget.release(size)

    def _add_exported(self, count: int) -> None:
        """Count records the server accepted, for the lane and for the batch sending them."""
        with self._stats_lock:
            self._exported_count += count
        tally = _batch_tally.get()
        if tally is not None:
            tally[0] += count

    def _add_errors(self, count: int) -> None:
        """Count records that failed to send, for the lane and for the batch sending them."""
        with self._stats_lock:
            self._error_count += count
        tally = _batch_tally.get()
        if tally is not None:
            tally[2] += count

    def _record_drop(
        self, item_type: str, reason: str, count: int = 1, log: bool = True, *, shed: bool = False
    ) -> None:
        """Count a dropped record, and say so at most once per window.

        ``shed`` marks a record dropped at enqueue, before any queue held it, which
        refuses the flushes that would otherwise not see it. Returns nothing and never
        raises: this runs on the producer's thread, in the path that is already losing
        data, and an exception here would turn a dropped span into a failed user call.
        """
        tally = _batch_tally.get()
        if tally is not None:
            tally[1] += count
        now = time.time()
        summary: str | None = None
        with self._stats_lock:
            if shed:
                self._shed_count += count
            self._dropped_count += count
            self._dropped_by_type[item_type] = self._dropped_by_type.get(item_type, 0) + count
            self._dropped_by_reason[reason] = self._dropped_by_reason.get(reason, 0) + count
            if self._first_drop_at is None:
                self._first_drop_at = now
            if log and now - self._last_drop_log_at >= _DROP_LOG_INTERVAL_SECONDS:
                self._last_drop_log_at = now
                self._dropped_at_last_log = self._dropped_count
                summary = self._drop_summary_locked(now)
        if summary is not None:
            logger.warning("%s", summary)

    def _log_send_failure(self, message: str, *args: Any) -> None:
        """Log a failed send at ERROR, at most once per window, with how many failed since.

        An outage fails every request, and a line each buried the one that said why. The
        first failure logs at once; the next within ``_DROP_LOG_INTERVAL_SECONDS`` are
        counted, and the next line, or the lane's shutdown, reports the count.
        """
        now = time.monotonic()
        with self._stats_lock:
            logged_at = self._failure_logged_at
            if logged_at is not None and now - logged_at < _DROP_LOG_INTERVAL_SECONDS:
                self._failures_unlogged += 1
                return
            self._failure_logged_at = now
            since, self._failures_unlogged = self._failures_unlogged, 0
        suffix = f" ({since} more sends failed since the last such line)" if since else ""
        logger.error(message + "%s", *args, suffix)

    def _log_unlogged_failures(self) -> None:
        """Report the failed sends no line has counted yet, at the lane's shutdown."""
        with self._stats_lock:
            since, self._failures_unlogged = self._failures_unlogged, 0
        if since:
            logger.error("cmpnd: %d more sends failed since the last such line; their records were not sent.", since)

    def log_drop_summary(self) -> None:
        """Emit the aggregate now, whatever the window says.

        For the end of a run, where the periodic line may be up to
        ``_DROP_LOG_INTERVAL_SECONDS`` out of date and nothing will follow it.

        Silent when the standing line already covers every drop: ``shutdown`` can
        run twice — once from the caller and once from the interpreter's exit
        handler — and repeating a total nobody has added to reads as a second
        incident.
        """
        self._own_process()
        now = time.time()
        with self._stats_lock:
            if self._dropped_count == self._dropped_at_last_log:
                return
            self._dropped_at_last_log = self._dropped_count
            self._last_drop_log_at = now
            summary = self._drop_summary_locked(now)
        logger.warning("%s", summary)

    def _drop_summary_locked(self, now: float) -> str:
        """One line naming how much was shed, over how long, of what, and why.

        Caller holds ``_stats_lock``. Built under the lock and logged outside it,
        so a slow handler never blocks the producer.
        """
        window = now - (self._first_drop_at or now)
        by_type = ", ".join(f"{name}={n}" for name, n in sorted(self._dropped_by_type.items()))
        by_reason = ", ".join(f"{name}={n}" for name, n in sorted(self._dropped_by_reason.items()))
        summary = f"cmpnd: shed {self._dropped_count} records over {window:.1f}s ({by_type}; reason: {by_reason})."
        if "queue_full" in self._dropped_by_reason:
            summary += (
                f" A queue reached its {self._config.max_queue_size} records: the exporter cannot send as"
                " fast as this program produces. Lower the trace volume or raise max_queue_size to buy time."
            )
        if "queue_bytes_full" in self._dropped_by_reason:
            summary += (
                f" Unsent records reached this process's {self._max_queue_bytes} bytes: the exporter cannot"
                " send as fast as this program produces. Lower the trace volume or raise max_queue_bytes"
                " (CMPND_MAX_QUEUE_BYTES) to buy time."
            )
        if "server_shed" in self._dropped_by_reason:
            summary += " The server is shedding load (429); records it shed are not sent again."
        if "rejected" in self._dropped_by_reason:
            summary += " The server rejected some records; the ERROR lines from cmpnd.exporter say why."
        return summary

    def health(self) -> ExporterHealth:
        """A consistent snapshot of the queue and the counters.

        The one supported way to read them. ``queue_depth`` is sampled per lane
        rather than locked across both, so under a live producer the two lane
        depths are each exact and their sum is a near-simultaneous reading — the
        distinction that matters for a caller watching a trend, not a ledger.
        """
        self._own_process()
        detail = self._detail_queue.qsize()
        lifecycle = self._lifecycle_queue.qsize() + len(self._held_starts)
        lane_bytes = self._bytes
        with lane_bytes.lock:
            held, in_flight = lane_bytes.held, lane_bytes.in_flight
        with self._stats_lock:
            return ExporterHealth(
                queue_depth=detail + lifecycle,
                detail_depth=detail,
                lifecycle_depth=lifecycle,
                queue_capacity=self._config.max_queue_size,
                exported=self._exported_count,
                dropped=self._dropped_count,
                errored=self._error_count,
                queued_bytes=held - in_flight,
                in_flight_bytes=in_flight,
                queue_bytes_capacity=self._max_queue_bytes,
                dropped_by_type=dict(self._dropped_by_type),
                dropped_by_reason=dict(self._dropped_by_reason),
            )

    # ------------------------------------------------------------------
    # Reading the lanes
    # ------------------------------------------------------------------

    def _next_item(self, timeout: float) -> ExportItem | None:
        """The next record to export, lifecycle lane first.

        Checked in this order on every pass, so a ``trace_finalize`` enqueued
        behind ten thousand spans is dispatched in the next flush rather than
        after them — which is what makes the split worth having even when
        nothing is being shed. Only the detail read blocks; the lifecycle lane is
        polled, so an idle exporter still sleeps in exactly one place.
        """
        try:
            return self._lifecycle_queue.get_nowait()
        except queue.Empty:
            pass
        try:
            return self._detail_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def _peek_pending(self) -> list[ExportItem]:
        """Everything queued, in dispatch order, without consuming it, held starts included."""
        with self._open_starts_lock:
            held = [item for item, _ in self._held_starts.values()]
        return list(self._lifecycle_queue.queue) + held + list(self._detail_queue.queue)

    def _drop_stranded(self) -> None:
        """Count what a closed lane's queues still hold as ``shutdown`` drops, and release it.

        Each record leaves a queue through one take, so a record the shutdown's own
        drain took is never counted here too.
        """
        for item in self._drain_pending():
            self._release_bytes(item.size, in_flight=False)
            self._record_drop(item.item_type, "shutdown")

    def report_unsent_at_exit(self, flush_seconds: float) -> None:
        """Say what the lane still held when the exit flush ran out of time. Once per process.

        The process exits next. A queued record is never sent, so it counts as an
        ``unsent_at_exit`` drop and its bytes are released. A batch still sending may
        have delivered some of its records, so batches are reported and not counted.
        """
        if self._reported_at_exit:
            return
        self._reported_at_exit = True
        queued = self._drain_pending()
        for item in queued:
            self._release_bytes(item.size, in_flight=False)
            self._record_drop(item.item_type, "unsent_at_exit", log=False)
        state = self._loop_state
        try:
            batches = list(state.in_flight.values()) if state is not None else []
        except RuntimeError:  # the sender changed the batches while they were read
            batches = []
        if not queued and not batches:
            return
        logger.warning(
            "cmpnd: the exit flush ran out of time after %.0fs. %d records (%.1f MB) were still queued and were"
            " not sent. %d batches of %d records (%.1f MB) were still sending, and some of those records may"
            " have landed. Call cmpnd.flush(timeout) before the program ends to give them time.",
            flush_seconds,
            len(queued),
            sum(item.size for item in queued) / 1_000_000,
            len(batches),
            sum(batch[2] for batch in batches),
            sum(batch[3] for batch in batches) / 1_000_000,
        )

    def _drain_pending(self, limit: int | None = None) -> list[ExportItem]:
        """Take what is queued, in dispatch order: everything, or the first ``limit`` records."""
        self._release_starts()
        items: list[ExportItem] = []
        for lane in (self._lifecycle_queue, self._detail_queue):
            while limit is None or len(items) < limit:
                try:
                    items.append(lane.get_nowait())
                except queue.Empty:
                    break
        return items

    def _connection_limits(self) -> httpx.Limits:
        """httpx's connection limits, with idle connections kept ``_KEEPALIVE_SECONDS``.

        httpx keeps an idle connection five seconds, the default flush interval itself,
        so a process that records now and then opened a connection, and handshook, for
        each flush. Sixty seconds stays under serve's two-minute idle timeout, so the
        client never reuses a connection serve has closed.
        """
        return httpx.Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=_KEEPALIVE_SECONDS)

    def _client_kwargs(self, *, asynchronous: bool = False, base_url: str | None = None) -> dict[str, Any]:
        """Shared httpx client construction args for the sender's and the sync
        clients, so both carry the same base URL, auth header, release
        ``User-Agent`` (``user_agent``), client-floor check (``client_floor``),
        the proxy and CA settings resolved once (``network``) and, in tests, the
        injected transport."""
        transport: Any = self._transport
        if asynchronous and transport is not None and not isinstance(transport, httpx.AsyncBaseTransport):
            transport = _SyncTransportAdapter(transport)
        return {
            "base_url": self._endpoints.addresses().ingest if base_url is None else base_url,
            "headers": {
                **user_agent.headers(),
                "X-API-Key": self._config.api_key,
                "Content-Type": "application/json",
            },
            "timeout": self._http_timeout,
            "limits": self._connection_limits(),
            "event_hooks": client_floor.async_event_hooks() if asynchronous else client_floor.event_hooks(),
            **network.client_kwargs(asynchronous=asynchronous, transport=transport),
        }

    # ------------------------------------------------------------------
    # The lane's task, on the sender's loop
    # ------------------------------------------------------------------

    def _state_for_running_loop(self) -> _LoopState:
        """This lane's client, wake event, permits and job slots on the running loop, built on first use."""
        loop = asyncio.get_running_loop()
        state = self._loop_state
        if state is None or state.loop is not loop:
            # Never asks the platform: on the loop, a lookup would hold up every lane.
            # A lane with no address yet learns it at its turn (`_follow_the_ingest_address`).
            kept = self._endpoints.kept()
            client = httpx.AsyncClient(**self._client_kwargs(asynchronous=True, base_url=kept.ingest if kept else ""))
            state = _LoopState(loop, client, max(1, int(self._config.max_export_workers)))
            self._loop_state = state
            self._client_failure_reported = False
        return state

    def _task_wake(self) -> asyncio.Event:
        return self._state_for_running_loop().wake

    def _wake_task(self) -> None:
        """Called on the sender's loop to wake this lane's task."""
        if self._closed:
            return
        try:
            state = self._state_for_running_loop()
        except Exception as e:  # noqa: BLE001 — the lane's task tries again at its next interval
            self._client_unavailable(e)
            return
        state.wake.set()

    async def _follow_the_ingest_address(self, state: _LoopState) -> bool:
        """Send this turn's batches to the ingest address that serves now.

        The platform's answer can change while the lane runs: the hosted platform's
        first answer replaces its built-in one, and a later one can move a key to
        another host. A new address gets a new client for the batches this turn
        starts. Batches already sending keep their client, so they finish where they
        were sent, and no record goes to both addresses.

        A platform that has never answered is asked off the loop, so the other
        lanes keep sending meanwhile. Says whether the lane has an address to send to.
        """
        has_address = bool(str(state.client.base_url).rstrip("/"))
        kept = self._endpoints.kept()
        if kept is None:
            try:
                kept = await _off_the_loop(self._endpoints.addresses)
            except Exception as e:  # noqa: BLE001 — records stay queued; the next turn asks again
                self._client_unavailable(e)
                return has_address
        ingest = kept.ingest
        if str(state.client.base_url).rstrip("/") == ingest:
            return True
        try:
            client = httpx.AsyncClient(**self._client_kwargs(asynchronous=True, base_url=ingest))
        except Exception as e:  # noqa: BLE001 — the lane keeps its client and tries at its next turn
            self._client_unavailable(e)
            return has_address
        if has_address:
            logger.info("cmpnd: sending new batches to the ingest address %s", ingest)
        state.retired.append(state.client)
        state.client = client
        return True

    def _ingest_moved(self, error: BaseException, method: str, path: str, client: httpx.Client | None = None) -> bool:
        """Point the lane's clients at a moved ingest address, and say whether it moved.

        A kept ingest address that does not connect, or answers a route with a 404
        that says the route is missing, may have moved, so the lane asks the platform
        again. When the answer sends the route anywhere but the address that failed,
        the next attempt goes there without spending the retry budget, even when
        another thread learned the address while this request was on the wire.
        """
        failed = _failed_address(error, path)
        if failed is None:
            return False
        return self._point_at(self._endpoints.rediscover(method, path, failed), client)

    async def _ingest_moved_async(
        self, error: BaseException, method: str, path: str, client: httpx.AsyncClient
    ) -> bool:
        """:meth:`_ingest_moved` for the sender's loop, which asks the platform off the loop."""
        failed = _failed_address(error, path)
        if failed is None:
            return False
        try:
            moved = await _off_the_loop(lambda: self._endpoints.rediscover(method, path, failed))
        except Exception:  # noqa: BLE001 — the address stays; the retry budget decides
            return False
        return self._point_at(moved, client)

    def _point_at(self, moved: Addresses | None, client: httpx.AsyncClient | httpx.Client | None) -> bool:
        if moved is None:
            return False
        logger.warning("cmpnd: the platform's ingest address is now %s; sending there.", moved.ingest)
        if client is not None:
            client.base_url = moved.ingest
        state = self._loop_state
        if state is not None:
            state.client.base_url = moved.ingest
        with self._sync_client_lock:
            if self._sync_client is not None:
                self._sync_client.base_url = moved.ingest
        return True

    def _client_unavailable(self, error: BaseException) -> None:
        """Report once that the lane's client could not be built, until one builds.

        It fails while the process has no file descriptors free, and the lane's task
        tries again every flush interval, so reporting each attempt would log one
        error per interval for as long as the shortage lasts.
        """
        if self._client_failure_reported:
            logger.debug("cmpnd still cannot build its HTTP client: %s", error)
            return
        self._client_failure_reported = True
        logger.error(
            "cmpnd could not build its HTTP client (%s: %s). Records stay queued, and it tries again "
            "every flush interval.",
            type(error).__name__,
            error,
        )
        self._add_errors(1)

    def _note_loop_error(self, error: BaseException) -> None:
        logger.error("Error in export loop: %s", error)
        self._add_errors(1)

    async def _turn(
        self,
        process_permits: asyncio.Semaphore | None,
        epoch: int | None = None,
        encoder: Callable[..., Awaitable[Any]] | None = None,
    ) -> None:
        """Drain what is queued, lifecycle lane first, and send it, without waiting batch by batch.

        A turn takes everything queued as one batch, then takes again whenever the
        lane has a free job slot and either ``batch_size`` records or a flush is
        waiting, while the earlier batches are still sending. So a backlog leaves in
        as few requests as the lane's posts can carry, and a request in its backoff
        holds up no records behind it.

        Each flush generation is confirmed once every record queued before it was
        asked for has been sent, including a flush asked for mid-turn, and however
        many records producers queue after it. One turn runs at a time per lane, and
        a turn whose task serves an earlier attachment (``epoch``) stops taking, so
        two tasks never drain one lane side by side.
        """
        async with self._state_for_running_loop().turn_lock:
            await self._turn_locked(process_permits, epoch, encoder)

    async def _turn_locked(
        self,
        process_permits: asyncio.Semaphore | None,
        epoch: int | None,
        encoder: Callable[..., Awaitable[Any]] | None = None,
    ) -> None:
        state = self._state_for_running_loop()
        if not await self._follow_the_ingest_address(state):
            return
        route = _Route(state.client, state.lane_permits, process_permits, state, encoder)
        batch_size = max(1, int(self._config.batch_size))
        # Records out of the queue and not yet sent stay within one queue's bound.
        budget = max(batch_size, int(self._config.max_queue_size))
        first = True
        while True:
            self._release_starts(older_than=self._start_hold_seconds())
            waiting_flush = self._confirm_covered(state)
            if epoch is not None and epoch != self._serve_epoch:
                return
            queued = self._lifecycle_queue.qsize() + self._detail_queue.qsize()
            # A settled record leaves once no batch of the lane is sending, so traces
            # that finish during a request follow it together when it returns.
            settled = self._settling_queued and not state.jobs
            wanted = queued > 0 and (first or queued >= batch_size or waiting_flush or settled)
            in_flight = sum(size for _, _, size, _ in state.in_flight.values())
            if wanted and state.jobs < state.slot_count and in_flight < budget:
                first = False
                self._wake_sent = False
                # Cleared before the take, so a record settled after it wakes the lane again.
                settling = self._settling_queued
                self._settling_queued = False
                await self._start_batch(budget - in_flight, route)
                if settling and self._lifecycle_queue.qsize() + self._detail_queue.qsize():
                    # The take is bounded by what is in flight, so it can leave settled
                    # records queued. They leave once the lane is free.
                    self._settling_queued = True
                continue
            if not state.in_flight and not (wanted and state.jobs):
                break
            await self._wait_for_progress(state)
        self._confirm_covered(state)
        self._log_recoveries()

    def _take(self, limit: int) -> tuple[list[ExportItem], int, int]:
        """Up to ``limit`` queued records, lifecycle first, and the queue position of the
        first taken from each queue (``sys.maxsize`` for a queue none came from).

        The records keep their share of the queue budget, now counted as in flight.
        """
        items: list[ExportItem] = []
        firsts = [sys.maxsize, sys.maxsize]
        with self._take_lock:
            for index, lane in enumerate((self._lifecycle_queue, self._detail_queue)):
                while len(items) < limit:
                    try:
                        items.append(lane.get_nowait())
                    except queue.Empty:
                        break
                    if firsts[index] == sys.maxsize:
                        firsts[index] = self._taken[index]
                    self._taken[index] += 1
        taken_bytes = sum(item.size for item in items)
        if taken_bytes:
            lane_bytes = self._bytes
            with lane_bytes.lock:
                lane_bytes.in_flight += taken_bytes
        return items, firsts[0], firsts[1]

    async def _start_batch(self, limit: int, route: _Route) -> None:
        """Take a batch and start sending it. Returns once its jobs exist.

        Waiting until the batch has counted its jobs keeps the next take honest: until
        then the lane's slots look free.
        """
        items, first_lifecycle, first_detail = self._take(limit)
        planned = asyncio.Event()
        tally = [0, 0, 0, 0]
        task = asyncio.get_running_loop().create_task(self._flush_batch_async(items, route, planned, tally))
        state = route.state
        assert state is not None
        state.in_flight[task] = (first_lifecycle, first_detail, len(items), sum(item.size for item in items))
        task.add_done_callback(functools.partial(self._batch_finished, state, items, tally))
        planned_waiter = asyncio.ensure_future(planned.wait())
        await asyncio.wait({task, planned_waiter}, return_when=asyncio.FIRST_COMPLETED)
        planned_waiter.cancel()

    def _batch_finished(
        self, state: _LoopState, items: list[ExportItem], tally: list[int], task: asyncio.Task[bool]
    ) -> None:
        held = state.in_flight.pop(task, None)
        # Once no batch is left in flight every recovery so far has settled. A busy lane,
        # whose batches never all settle at once, reports those older than the interval.
        self._log_recoveries(older_than=_RECOVERY_LOG_SECONDS if state.in_flight else None)
        if task.cancelled() and self._shutdown.is_set():
            # A shutdown that ran out of time cancelled it (_cancel_in_flight).
            self._drop_unsent(items, tally, "shutdown_timeout")
        if held is not None:
            self._release_bytes(held[3], in_flight=True)
        state.progress.set()
        error = None if task.cancelled() else task.exception()
        if error is not None:
            self._note_loop_error(error)
        if held is not None and (task.cancelled() or error is not None or not task.result()):
            self._charge_refusal(held[0], held[1])

    def _charge_refusal(self, first_lifecycle: int, first_detail: int) -> None:
        """Mark every waiting flush that covers a record of a batch the server refused
        part of. A flush marked after this runs was asked for once the batch had
        finished, so it never covered the batch's records."""
        with self._flush_cond:
            for mark in self._flush_marks:
                if first_lifecycle < mark.lifecycle or first_detail < mark.detail:
                    mark.refused = True

    def _confirm_covered(self, state: _LoopState) -> bool:
        """Confirm, in order, each flush whose records have all been handed to batches
        that finished sending. True while a flush still waits.

        The queues are FIFO, so the records a flush covers are the first so many each
        queue hands out.
        """
        while True:
            with self._flush_cond:
                if not self._flush_marks:
                    return False
                mark = self._flush_marks[0]
                generation, lifecycle, detail = mark.generation, mark.lifecycle, mark.detail
            if self._taken[0] < lifecycle or self._taken[1] < detail:
                return True
            if any(first_l < lifecycle or first_d < detail for first_l, first_d, _, _ in state.in_flight.values()):
                return True
            with self._flush_cond:
                self._flush_marks.pop(0)
                if mark.refused or self._shed_count != mark.shed:
                    self._flush_refused.append(generation)
            self._confirm_flush(generation)

    async def _wait_for_progress(self, state: _LoopState) -> None:
        """Wait until a job finishes, the lane is woken, or the flush interval passes."""
        if state.progress.is_set() or state.wake.is_set():
            state.progress.clear()
            state.wake.clear()
            return
        waiters = {asyncio.ensure_future(state.progress.wait()), asyncio.ensure_future(state.wake.wait())}
        try:
            await asyncio.wait(
                waiters,
                timeout=max(0.01, float(self._config.flush_interval_seconds)),
                return_when=asyncio.FIRST_COMPLETED,
            )
        finally:
            for waiter in waiters:
                waiter.cancel()
        state.progress.clear()
        state.wake.clear()

    def _confirm_flush(self, generation: int) -> None:
        with self._flush_cond:
            if generation > self._flush_completed_gen:
                self._flush_completed_gen = generation
            self._flush_cond.notify_all()

    def _wait_before_retry(self, seconds: float) -> bool:
        """Wait out a backoff, interruptibly. False means "stop retrying".

        The wait runs on the exporter's own threads, so a plain sleep would hold
        the process open for the length of the budget at exit. Waiting on the
        shutdown event instead ends it the moment shutdown is signalled — and
        means the drain that runs *after* shutdown gets no retries at all, which
        is the right trade: it must not delay the exit it is part of.
        """
        if seconds <= 0:
            return not self._shutdown.is_set()
        return not self._shutdown.wait(seconds)

    def _send_json_retrying(self, client: httpx.Client, method: str, path: str, payload: Any) -> httpx.Response:
        return self._send_retrying(method, path, lambda: _send_json(client, method, path, payload), client=client)

    def _send_retrying(
        self,
        method: str,
        path: str,
        send: Callable[[], httpx.Response],
        *,
        retryable: Callable[[BaseException], bool] = _is_retryable_export_error,
        tally: retry.TransientTally | None = None,
        client: httpx.Client | None = None,
    ) -> httpx.Response:
        """`_send_json` + `raise_for_status`, riding through transient blips.

        Retries a failure the retryable-error contract calls transient (see
        `_is_retryable_export_error`) on `cmpnd.retry`'s budget: jittered
        exponential backoff, floored by any `Retry-After` the server sent and
        capped so no hop can park the exporter, spanning a window sized on the
        longest transient outage we've measured. A final refusal propagates
        on the first attempt so the caller can account for it immediately.

        An exhausted budget raises ExportRetriesExhausted naming the count and
        the window, so a run that could not be saved says what it endured.

        ``retryable`` replaces the data sends' rule for a caller with a different one.
        ``tally`` lets several calls share one budget: a caller passes the same tally
        to each, and once it is spent every later call gives up at its first failure.
        """
        tally = tally if tally is not None else retry.TransientTally()
        ridden_before = tally.count
        # A moved ingest address earns one attempt at the new address outside the
        # budget. ``client`` is the client ``send`` uses, which a newer address may
        # have retired, so the move repoints it too. A later move, and a missing
        # route the platform could not be asked about, spend the budget like any
        # transient failure, so a batch outlives a discovery outage and the loop
        # always ends.
        moved_once = False
        while True:
            # When this attempt began, so time spent in downtime, its requests
            # included, leaves the budget.
            sent_at = time.monotonic()
            try:
                response = send()
                response.raise_for_status()
                self._note_downtime_ended()
                if tally.count > ridden_before:
                    self._note_ridden_through(tally.count - ridden_before)
                    logger.warning("cmpnd: rode through %s to %s %s", tally.describe(time.monotonic()), method, path)
                return response
            except Exception as e:
                if self._ingest_moved(e, method, path, client) and not moved_once:
                    moved_once = True
                    continue
                resp = e.response if isinstance(e, httpx.HTTPStatusError) else None
                if resp is not None:
                    self._note_status(resp)
                if resp is not None and retry.is_downtime(resp):
                    delay = retry.downtime_delay(resp)
                    self._note_downtime(resp)
                    if not self._wait_before_retry(delay):
                        raise ExportRetriesExhausted(f"{method} {path} stopped during scheduled downtime: {e}") from e
                    tally.pause(time.monotonic() - sent_at)
                    continue
                if resp is not None:
                    self._note_downtime_ended()
                if not (retryable(e) or (resp is not None and answers_a_missing_route(resp))):
                    raise
                tally.record(
                    str(resp.status_code) if resp is not None else type(e).__name__,
                    at=time.monotonic(),
                    sample=str(e),
                )
                now = time.monotonic()
                delay = tally.export_delay(now, resp)
                if delay is None or not self._wait_before_retry(delay):
                    self._note_ridden_through(tally.count - ridden_before)
                    raise ExportRetriesExhausted(f"{method} {path} gave up after {tally.describe(now)}: {e}") from e

    def _note_status(self, response: httpx.Response) -> None:
        """Record a non-2xx answer for the end-of-run diagnosis."""
        with self._stats_lock:
            self._observed_statuses[response.status_code] = self._observed_statuses.get(response.status_code, 0) + 1
            body = (response.text or "").strip()
            if body:
                self._last_error_body = body[:400]

    def _log_recoveries(self, *, older_than: float | None = None) -> None:
        """Log what the requests that recovered since the last such line rode through, in one
        line. With ``older_than``, only once the first of them recovered that many seconds ago."""
        with self._stats_lock:
            recoveries = self._recoveries
            if not recoveries.requests:
                return
            first = recoveries.first_added_at
            if older_than is not None and first is not None and time.monotonic() - first < older_than:
                return
            self._recoveries = retry.Recoveries()
        logger.warning("cmpnd: %s", recoveries.describe())

    def _note_downtime(self, response: httpx.Response) -> None:
        """Log once that the platform is in scheduled downtime, with the operator's message.

        Downtime does not spend the retry budget: each send waits it out at the
        server's ``Retry-After``, with jitter, and holds the work behind it in the
        queue. The queue's byte budget still bounds what it holds.
        """
        message = retry.downtime_message(response)
        with self._stats_lock:
            if self._downtime_message == message:
                return
            self._downtime_message = message
        logger.warning(
            "cmpnd: the platform is in scheduled downtime: %s Traces wait in the queue until it ends.", message
        )

    def _note_downtime_ended(self) -> None:
        with self._stats_lock:
            if self._downtime_message is None:
                return
            self._downtime_message = None
        logger.warning("cmpnd: the platform's scheduled downtime ended; sending the traces that waited")

    def _note_ridden_through(self, count: int) -> None:
        with self._stats_lock:
            self._transient_ridden += count

    def failure_summary(self) -> str:
        """What the wire answered, for a caller reporting a failed export.

        An error count alone can't tell a saturated backend from a rejected
        payload; the status distribution and one body can.
        """
        self._own_process()
        with self._stats_lock:
            statuses = dict(self._observed_statuses)
            ridden = self._transient_ridden
            body = self._last_error_body
        if not statuses:
            return "no non-2xx responses observed"
        mix = ", ".join(f"{code}={n}" for code, n in sorted(statuses.items()))
        summary = f"non-2xx observed: {mix}; transient answers ridden through: {ridden}"
        if body:
            summary += f"; sample body: {body}"
        return summary

    def _flush_batch(self, batch: list[ExportItem], timeout: float | None = None) -> bool:
        """Send ``batch`` now and wait up to ``timeout`` for it, from a thread that is not the sender's.

        The sender sends through :meth:`_flush_batch_async` on its own loop. This runs
        the same code on a private loop, with a client of its own, for the last records
        of a lane whose sender is not running and for a test that drives one batch.

        The loop runs on a helper OS thread, started like the sender's, and is built like
        the sender's, so it never touches an event loop the caller's thread runs or has
        set, and an app's event loop policy never runs it. When ``timeout``
        passes first the send is cancelled, and each record it had not yet accounted
        for counts as dropped. Returns whether the server accepted every record in time.

        The timeout can pass before the helper has created its send, so the caller marks
        the send abandoned and the helper checks the mark, under one lock: either the
        caller finds the send and cancels it, or the helper finds the mark and sends
        nothing. A cancelled send gets ``_CANCEL_GRACE_SECONDS`` to unwind, so a record
        the server accepted as the timeout passed counts as exported, not dropped.
        """
        if not batch:
            return True
        tally = [0, 0, 0, 0]
        running: list[tuple[asyncio.AbstractEventLoop, asyncio.Task[bool]]] = []
        finished: _queue.SimpleQueue[bool] = _queue.SimpleQueue()
        handoff = threading.Lock()
        abandoned = [False]

        async def run() -> bool:
            async with httpx.AsyncClient(**self._client_kwargs(asynchronous=True)) as client:
                state = _LoopState(asyncio.get_running_loop(), client, max(1, int(self._config.max_export_workers)))
                route = _Route(client, state.lane_permits, None, state)
                try:
                    return await self._flush_batch_async(batch, route, tally=tally)
                finally:
                    self._log_recoveries()

        def send() -> None:
            loop: asyncio.AbstractEventLoop | None = None
            accepted = False
            try:
                with handoff:
                    if abandoned[0]:
                        return
                    # The sender's kind of loop, never the policy's: an app's uvloop, or
                    # gevent's selector, is not ours to run a send on.
                    loop = process_sender._new_event_loop()
                    task = loop.create_task(run())
                    running.append((loop, task))
                accepted = loop.run_until_complete(task)
            except BaseException as e:  # noqa: BLE001 — a cancelled or failed send is counted below
                if not isinstance(e, asyncio.CancelledError):
                    logger.error("cmpnd could not send its last records: %s", e)
            finally:
                if loop is not None:
                    loop.close()
                finished.put(accepted)

        try:
            process_sender._start_os_thread(send)
        except Exception as e:  # noqa: BLE001 — no thread to send from, so nothing is sent
            logger.error("cmpnd could not start a thread to send its last records: %s", e)
            self._drop_unsent(batch, tally, "sender_unavailable")
            return False
        try:
            return finished.get(timeout=timeout)
        except _queue.Empty:
            pass
        with handoff:
            abandoned[0] = True
            started = list(running)
        for loop, task in started:
            try:
                loop.call_soon_threadsafe(task.cancel)
            except RuntimeError:  # the send finished as the timeout passed
                pass
        if started:
            try:
                finished.get(timeout=_CANCEL_GRACE_SECONDS)
            except _queue.Empty:
                pass
        self._drop_unsent(batch, tally, "shutdown_timeout")
        return False

    def _drop_unsent(self, batch: list[ExportItem], tally: list[int], reason: str) -> None:
        """Count as dropped each record of ``batch`` its send never accounted for.

        Counted in queue entries, which the batch's sends settle (``_settle``), not in
        published records: a full trace publishes its spans too, from one entry.
        """
        unsent = len(batch) - tally[3]
        if unsent <= 0:
            return
        by_type: dict[str, int] = {}
        for item in batch:
            by_type[item.item_type] = by_type.get(item.item_type, 0) + 1
        # Which records went unsent is unknown, so the count goes to the batch's most
        # common record type.
        self._record_drop(max(by_type, key=lambda kind: by_type[kind]), reason, unsent, log=False)

    async def _flush_batch_async(
        self,
        batch: list[ExportItem],
        route: _Route,
        planned: asyncio.Event | None = None,
        tally: list[int] | None = None,
    ) -> bool:
        """Send a batch of items to the backend, its requests concurrent, along ``route``.

        ``planned`` is set once the batch has counted its jobs on the route's slots,
        before any of them sends. ``tally``, when given, receives the batch's counts
        of records published, dropped and errored as they happen. Returns whether the
        server accepted every record.
        """
        if not batch:
            if planned is not None:
                planned.set()
            return True

        # This batch's own counts, for its INFO line. Other batches of the lane send
        # beside it, so the lane's totals cannot tell its share apart.
        tally = tally if tally is not None else [0, 0, 0, 0]
        _batch_tally.set(tally)

        # --- Phase 1: Organize items by type (sequential) ---

        traces_to_send: list[dict[str, Any]] = []
        # Updates to eval and optimization runs in the order they were recorded, each
        # with the run it updates: a run's updates must land in that order.
        run_updates: list[tuple[str, bool, Callable[[], Coroutine[Any, Any, None]]]] = []
        trace_starts: list[tuple[str, dict[str, Any]]] = []
        trace_finalizes: list[tuple[str, dict[str, Any]]] = []
        spans_by_trace: dict[str, list[dict[str, Any]]] = {}
        # Creation bodies carry attribution. Finalization can resolve the shared
        # decision when it overtakes detail, but never restates creation fields.
        context_bodies: list[tuple[ExportContext, dict[str, Any], bool]] = []

        for item in batch:
            if item.item_type == "trace":
                body = cast("SealedBody", item.data).wire_dict()
                traces_to_send.append(body)
                if item.export_context is not None:
                    context_bodies.append((item.export_context, body, True))
                spans = body.get("spans")
                carried = spans if isinstance(spans, list) else []
                for export_context, carried_span in zip(item.span_export_contexts, carried):
                    if isinstance(carried_span, dict):
                        context_bodies.append((export_context, carried_span, True))
            elif item.item_type == "eval_run":
                eval_dict = cast("EvalRunRecord", item.data).to_api_dict()
                run_updates.append(
                    (
                        f"eval:{eval_dict.get('eval_run_id')}",
                        False,
                        functools.partial(self._send_eval_runs, route, [eval_dict]),
                    )
                )
            elif item.item_type == "optimization_progress":
                trk = cast("OptimizationRunRecord", item.data)
                run_id = str(trk.optimization_run_id)
                # Carry the tracker, not its payload: the sender builds the payload when
                # the update's turn in its run's line comes, so it carries only what the
                # updates before it did not deliver.
                run_updates.append(
                    (
                        f"optimization:{run_id}",
                        True,
                        functools.partial(self._send_optimization_progress, route, [(run_id, trk)]),
                    )
                )
            elif item.item_type == "trace_start":
                start = cast("SealedBody", item.data)
                body = start.wire_dict()
                trace_starts.append((start.trace_id, body))
                if item.export_context is not None:
                    context_bodies.append((item.export_context, body, True))
            elif item.item_type == "trace_finalize":
                finalize = cast("SealedBody", item.data)
                trace_finalizes.append((finalize.trace_id, finalize.wire_dict()))
                if item.export_context is not None:
                    context_bodies.append((item.export_context, trace_finalizes[-1][1], False))
            elif item.item_type == "span":
                span_dict = cast("SealedBody", item.data).wire_dict()
                trace_id = str(span_dict.get("trace_id") or "")
                if not trace_id:
                    logger.warning("Dropping span without trace_id")
                    _settle(1)
                    continue
                spans_by_trace.setdefault(trace_id, []).append(span_dict)
                if item.export_context is not None:
                    context_bodies.append((item.export_context, span_dict, True))

        await self._stamp_export_contexts(context_bodies, route)

        # Coalesce start + batch within one flush: if a trace's full
        # batch trace is in this same flush, it carries the same started fact and
        # labels, so the in_progress start POST is redundant — drop it to save
        # the round-trip for a fast trace. A start
        # whose finalize lands in a LATER flush still ships, which is the whole
        # point: the trace is visible while it runs.
        # The starts dropped here because a full trace in this batch carries them, by trace.
        folded_starts: dict[str, int] = {}
        if trace_starts and traces_to_send:

            def start_is_in_body(trace_id: str, start: dict[str, Any]) -> bool:
                for full in traces_to_send:
                    if str(full.get("trace_id")) != trace_id:
                        continue
                    if not all(fact in full.get("metadata_facts", []) for fact in start.get("metadata_facts", [])):
                        continue
                    if "started_fact" not in start:
                        return True
                    if full.get("started_fact") == start["started_fact"]:
                        return True
                return False

            kept_starts = [pair for pair in trace_starts if not start_is_in_body(*pair)]
            # A start its full trace carries is settled with that trace.
            for trace_id, _ in trace_starts:
                folded_starts[trace_id] = folded_starts.get(trace_id, 0) + 1
            for trace_id, _ in kept_starts:
                folded_starts[trace_id] -= 1
            trace_starts = kept_starts

        # A span is sent exactly once. When its trace ships in this same flush it
        # rides that trace's body and is taken off the spans route; otherwise the
        # spans route is the only way it reaches the server. This is the one
        # place that decides, so no producer can make both happen.
        #
        # Sending it twice is not merely wasteful upload: POST /traces and
        # POST /traces/{id}/spans write the same trace's rows, so a span on both
        # routes at once is two concurrent writers racing over one trace — the
        # shape the server has to be lock-ordered against. Not emitting the pair
        # is the SDK's half of that.
        #
        # A trace's own spans are already in its body (``completed_trace_body`` writes
        # them), so a span is folded in only when the body does not
        # already carry its span_id.
        # The queue entries each full trace settles: its own, the span entries it carries,
        # and the starts it carries, once, with the first full trace of their id.
        trace_entries: list[_TraceEntries] = []
        for trace_dict in traces_to_send:
            trace_id = str(trace_dict.get("trace_id"))
            queued_spans = spans_by_trace.pop(trace_id, [])
            queued_ids = collections.Counter(str(span.get("span_id")) for span in queued_spans)
            trace_entries.append(_TraceEntries(folded_starts.pop(trace_id, 0), queued_ids))
            # The queued completion sealed the span before the final trace body.
            # Preserve that first snapshot even when a mutable builder appears in both.
            body_spans = [span for span in trace_dict.get("spans", []) if str(span.get("span_id")) not in queued_ids]
            carried = {str(span.get("span_id")) for span in body_spans}
            for span_dict in queued_spans:
                span_id = str(span_dict.get("span_id"))
                if span_id in carried:
                    continue
                carried.add(span_id)
                body_spans.append(span_dict)
            trace_dict["spans"] = body_spans

        # --- Phase 2: concurrent dispatch, one job per unit of sending ---

        sends: list[Coroutine[Any, Any, None]] = []
        if traces_to_send:
            sends.append(self._send_traces(route, traces_to_send, trace_entries))
        # The queue entries each send's job settles once the send is done. The trace and
        # span sends settle their own, a request at a time, so a cancelled send has
        # settled only what its finished requests carried.
        weights = [0] * (1 if traces_to_send else 0)
        # One job per trace, not one for all of them. Spans are essentially all the
        # volume, so one job looping trace by trace made N concurrent traces cost N
        # sequential round trips per flush. serve keeps spans that arrive before
        # their trace's start, so they need no order.
        for trace_id, span_list in spans_by_trace.items():
            sends.append(self._send_spans_for_trace(route, trace_id, span_list))
            weights.append(0)
        # One job per start and per finalize, so a batch that took a backlog of many
        # traces does not walk them one round trip at a time. A trace's finalize waits
        # in its trace's line for the start: serve keeps no completion for a trace it
        # has no row for, so a finalize that overtook its start would be lost and the
        # trace would read in progress for good. A start is recorded before its
        # finalize, so lining the starts up first keeps the recorded order.
        lined: list[tuple[str, bool, Callable[[], Coroutine[Any, Any, None]]]] = [
            (f"trace:{start[0]}", False, functools.partial(self._send_trace_starts, route, [start]))
            for start in trace_starts
        ]
        lined.extend(
            (f"trace:{finalize[0]}", False, functools.partial(self._send_trace_finalizes, route, [finalize]))
            for finalize in trace_finalizes
        )
        run_updates = lined + run_updates
        state = route.state
        # Each send's place in its run's line. Lined up here, before the next batch is
        # taken, so a run's updates wait in the order they were recorded.
        tickets: list[_RunTicket | None] = [None] * len(sends)
        batch_task = asyncio.current_task()
        for run, progress, update in run_updates:
            sends.append(update())
            weights.append(1)
            tickets.append(state.follow(run, progress, batch_task) if state is not None else None)
        if state is not None:
            # An update that waits for its run counts once its turn comes: it holds no
            # job until then, so it never stops the lane taking other records.
            state.jobs += sum(1 for ticket in tickets if ticket is None or ticket.after is None)
        if planned is not None:
            planned.set()

        async def job(send: Coroutine[Any, Any, None], ticket: _RunTicket | None, entries: int) -> None:
            if state is None:
                await send
                _settle(entries)
                return
            counted = ticket is None or ticket.after is None
            try:
                if ticket is not None and ticket.after is not None and ticket.cut is not None:
                    # asyncio.wait, because a cancelled await would cancel the future
                    # the next update in the line also waits on.
                    await asyncio.wait((ticket.after, ticket.cut), return_when=asyncio.FIRST_COMPLETED)
                    if ticket.cut.done():
                        logger.debug(f"A newer progress update to {ticket.run} carries this one")
                        _settle(entries)
                        return
                    ticket.started = True
                    state.jobs += 1
                    counted = True
                async with state.slots:
                    await send
                _settle(entries)
            finally:
                # Never awaited when cut or cancelled first: closing it spares the warning.
                send.close()
                if ticket is not None:
                    state.finished(ticket)
                if counted:
                    state.jobs -= 1
                state.progress.set()

        jobs = (job(send, ticket, entries) for send, ticket, entries in zip(sends, tickets, weights, strict=True))
        for outcome in await asyncio.gather(*jobs, return_exceptions=True):
            if isinstance(outcome, BaseException):
                logger.error(f"Unexpected error in parallel dispatch: {outcome}")
                self._add_errors(1)

        # One default-verbosity confirmation per batch that did something, so a
        # user at INFO can tell "configured" from "actually published". Reports the
        # records the server accepted, NOT what we attempted, so a rejected or
        # dropped item never reads as a false success; failures show in the
        # dropped/errors counts instead. Per-endpoint logs stay at DEBUG.
        published, dropped, errored, _ = tally
        if published or dropped or errored:
            logger.info(
                "cmpnd: published %d records (dropped=%d, errors=%d)",
                published,
                dropped,
                errored,
            )
        return not dropped and not errored

    async def _request(self, route: _Route, send: Callable[[], Awaitable[httpx.Response]]) -> httpx.Response:
        """One request under the route's lane permit and, on the sender's loop, the process's.

        Held for the request alone, never across a backoff, so a lane that is waiting
        out a retry delays no other.
        """
        lane_permits, process_permits = route.lane_permits, route.process_permits
        if process_permits is None:
            async with lane_permits:
                return await send()
        # The lane's permit first: a request waiting on its own lane must not hold
        # one of the process's, which every other key needs.
        async with lane_permits, process_permits:
            return await send()

    async def _wait_before_retry_async(self, seconds: float) -> bool:
        """:meth:`_wait_before_retry` on the sender's loop: False means "stop retrying"."""
        if seconds <= 0:
            return not self._shutdown.is_set()
        deadline = time.monotonic() + seconds
        while True:
            if self._shutdown.is_set():
                return False
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return True
            await asyncio.sleep(min(remaining, 0.1))

    async def _send_json_retrying_async(self, route: _Route, method: str, path: str, payload: Any) -> httpx.Response:
        """Encode ``payload`` once, then send it on the retry budget."""
        body = await self._encode(route, _encode_one, method, path, payload)
        return await self._send_body_retrying(route, body)

    async def _encode(self, route: _Route, encode: Callable[..., Any], *args: Any) -> Any:
        """Run an encoding job on the route's encoding threads, or on the loop when it has none.

        Serializing and compressing a large body takes long enough to stall every other
        lane's I/O on the sender's one loop, so the sender hands it to its threads.
        """
        if route.encoder is None:
            return encode(*args)
        return await route.encoder(encode, *args)

    async def _send_body_retrying(self, route: _Route, body: _Body) -> httpx.Response:
        """Send an encoded body on the retry budget."""

        async def send() -> httpx.Response:
            return await route.client.request(body.method, body.path, content=body.content, headers=_GZIP_HEADERS)

        return await self._send_retrying_async(route, body.method, body.path, send)

    async def _send_retrying_async(
        self,
        route: _Route,
        method: str,
        path: str,
        send: Callable[[], Awaitable[httpx.Response]],
        *,
        retryable: Callable[[BaseException], bool] = _is_retryable_export_error,
        tally: retry.TransientTally | None = None,
    ) -> httpx.Response:
        """:meth:`_send_retrying` on the sender's loop: the same budget, rules and accounting.

        A request that recovers adds to the lane's recoveries rather than logging, so an
        outage that ends with many requests retrying logs one line once they settle
        (:meth:`_log_recoveries`).
        """
        tally = tally if tally is not None else retry.TransientTally()
        ridden_before = tally.count
        before = retry.snapshot(tally)
        # One attempt at a moved address outside the budget, and missing routes on
        # the budget, as in _send_retrying.
        moved_once = False
        while True:
            # When this attempt began, so time spent in downtime, its requests
            # included, leaves the budget.
            sent_at = time.monotonic()
            try:
                response = await self._request(route, send)
                response.raise_for_status()
                self._note_downtime_ended()
                if tally.count > ridden_before:
                    self._note_ridden_through(tally.count - ridden_before)
                    with self._stats_lock:
                        self._recoveries.add(tally, before, method, path, at=time.monotonic())
                return response
            except Exception as e:
                if await self._ingest_moved_async(e, method, path, route.client) and not moved_once:
                    moved_once = True
                    continue
                resp = e.response if isinstance(e, httpx.HTTPStatusError) else None
                if resp is not None:
                    self._note_status(resp)
                if resp is not None and retry.is_downtime(resp):
                    delay = retry.downtime_delay(resp)
                    self._note_downtime(resp)
                    if not await self._wait_before_retry_async(delay):
                        raise ExportRetriesExhausted(f"{method} {path} stopped during scheduled downtime: {e}") from e
                    tally.pause(time.monotonic() - sent_at)
                    continue
                if resp is not None:
                    self._note_downtime_ended()
                if not (retryable(e) or (resp is not None and answers_a_missing_route(resp))):
                    raise
                tally.record(
                    str(resp.status_code) if resp is not None else type(e).__name__,
                    at=time.monotonic(),
                    sample=str(e),
                )
                now = time.monotonic()
                delay = tally.export_delay(now, resp)
                if delay is None or not await self._wait_before_retry_async(delay):
                    self._note_ridden_through(tally.count - ridden_before)
                    raise ExportRetriesExhausted(f"{method} {path} gave up after {tally.describe(now)}: {e}") from e

    # ------------------------------------------------------------------
    # Program names
    # ------------------------------------------------------------------

    async def _stamp_export_contexts(
        self, bodies: list[tuple[ExportContext, dict[str, Any], bool]], route: _Route
    ) -> None:
        """Resolve shared producer decisions once, before dispatching any route."""
        waiting: dict[str, bool] = {}
        for export_context, _, _ in bodies:
            name = export_context.program_name
            if not export_context.resolved and name is not None:
                waiting[name.name] = waiting.get(name.name, True) and name.generated
        tally = retry.TransientTally()
        for name in self._program_names.unsettled(waiting):
            if tally.exhausted(time.monotonic()):
                self._warn_program_name(name, "the batch's retry budget is spent; later traces will try again")
                continue
            await self._resolve_program_name_async(name, tally, route, generated=waiting[name])
        for export_context, body, creation in bodies:
            if not export_context.resolved:
                name = export_context.program_name
                export_context.program_id = self._program_names.program_id(name.name) if name else None
                export_context.resolved = True
            export_context.stamp(body, creation=creation)

    def resolve_program_name(self, name: str, *, generated: bool = False) -> str | None:
        """The program id for a program name, resolved now on the caller's thread.

        For a record that must carry its program id when it is sent synchronously,
        such as an eval run's or an optimization run's start. ``generated`` says the
        SDK generated the name for a program its user never named. It shares the
        answers the flush keeps, so a name the flush resolved costs no request here,
        and the reverse. Returns None when serve refused the name or could not be
        reached, and the record goes without an id.
        """
        self._own_process()
        if not self._program_names.unsettled([name]):
            return self._program_names.program_id(name)
        client = self._sync_http_client()
        path = _program_name_path(name)

        def send() -> httpx.Response:
            if generated:
                return client.request("PUT", path, json={"generated": True})
            return client.request("PUT", path)

        try:
            response = self._send_retrying(
                "PUT", path, send, retryable=_may_retry_a_name_resolve, tally=retry.TransientTally(), client=client
            )
        except Exception as e:
            self._settle_program_name_failure(name, e)
        else:
            self._settle_program_name(name, response)
        return self._program_names.program_id(name)

    async def _resolve_program_name_async(
        self,
        name: str,
        tally: retry.TransientTally,
        route: _Route,
        *,
        generated: bool = False,
    ) -> None:
        """Ask serve for a name's program id, and settle the name unless serve was unreachable.

        A generated name's request has the body ``{"generated": true}``, so a program it
        allocates does not count toward the plan's program limit. A declared name's has
        no body, which serve reads as a name a user gave. A 429, a 5xx or an unreachable
        server is retried on the batch's shared budget (see
        `_may_retry_a_name_resolve`), and a spent budget leaves the name unsettled for
        the next batch. A refusal settles the name with no id. Each name warns once.
        """
        path = _program_name_path(name)

        async def send() -> httpx.Response:
            if generated:
                return await route.client.request("PUT", path, json={"generated": True})
            return await route.client.request("PUT", path)

        try:
            response = await self._send_retrying_async(
                route, "PUT", path, send, retryable=_may_retry_a_name_resolve, tally=tally
            )
        except Exception as e:
            self._settle_program_name_failure(name, e)
            return
        self._settle_program_name(name, response)

    def _settle_program_name_failure(self, name: str, error: Exception) -> None:
        if isinstance(error, httpx.HTTPStatusError):
            status = error.response.status_code
            self._program_names.settle(name, None)
            if status in (404, 405):
                self._warn_program_name(name, "the server has no program names")
            else:
                self._warn_program_name(name, f"the server refused it with {status}: {_error_text(error.response)}")
            return
        self._warn_program_name(name, f"the server gave no answer ({error}); later traces will try again")

    def _settle_program_name(self, name: str, response: httpx.Response) -> None:
        try:
            program_id = response.json().get("program_id")
        except (ValueError, AttributeError):
            program_id = None
        if not isinstance(program_id, str) or not program_id:
            self._program_names.settle(name, None)
            self._warn_program_name(name, "the server's answer had no program id")
            return
        self._program_names.settle(name, program_id)

    def _warn_program_name(self, name: str, reason: str) -> None:
        if self._program_names.first_warning(name):
            logger.warning("cmpnd: traces of program %r are sent without a program id: %s.", name, reason)

    def _reject(self, rejection: rejections.Rejection, subject: str, drops: dict[str, int], breakdown: str) -> None:
        """Count, log and warn about records the server rejected for good.

        The records are dropped, not errored: a resend would fail the same way, and
        the ``rejected`` reason keeps them apart from a full queue and from server
        backpressure. One ERROR line per rejection holds the server's facts, and
        :func:`rejections.warn_once` raises the user-visible warning once per status
        and error code. Nothing here raises into the export thread.
        """
        total = sum(drops.values())
        for item_type, count in drops.items():
            if count:
                self._record_drop(item_type, "rejected", count=count, log=False)
        message = rejections.describe(rejection, subject, f"{_count(total, 'record')} ({breakdown})")
        logger.error("%s", message)
        rejections.warn_once(rejection, message, dropped=total)

    # ------------------------------------------------------------------
    # Individual send methods (run on the sender's loop)
    # ------------------------------------------------------------------

    async def _send_traces(
        self, route: _Route, traces_to_send: list[dict[str, Any]], entries: list[_TraceEntries]
    ) -> None:
        """Full traces, packed into as few bodies as ``_REQUEST_BYTES`` allows, sent side by side.

        ``entries`` holds the queue entries each trace settles: its own and its folded spans'.
        Encodes one body at a time, at most the lane's ``max_export_workers`` ahead of
        the requests that send them, as ``_send_spans_for_trace`` does.
        """
        window = asyncio.Semaphore(max(1, int(self._config.max_export_workers)))
        sends: list[asyncio.Future[None]] = []

        async def send(body: _Body | _SplitTrace) -> None:
            try:
                if isinstance(body, _Body):
                    await self._send_trace_body_once(route, body, traces_to_send)
                    _settle(sum(entries[i].total for i in body.records))
                    return
                trace = traces_to_send[body.index]
                folded = entries[body.index]
                trace_id = trace["trace_id"]
                opening = {k: v for k, v in trace.items() if k not in ("spans", "completion_fact", "metadata_facts")}
                await self._send_trace_starts(route, [(trace_id, opening)])
                _settle(folded.starts)
            finally:
                # Return the start's slot before the chunks draw from the same
                # window, even when the lane has only one worker.
                window.release()
            await self._send_spans_for_trace(route, trace_id, trace["spans"], folded=folded.spans, window=window)
            async with window:
                end = {k: v for k, v in trace.items() if k not in ("spans", "started_fact")}
                await self._send_trace_finalizes(route, [(trace_id, end)])
                _settle(1)

        start, carried = 0, None
        try:
            while start < len(traces_to_send):
                await window.acquire()
                try:
                    body, start_next, carried = await self._encode(
                        route, _encode_next_traces, traces_to_send, start, carried
                    )
                except Exception as e:  # noqa: BLE001 — a body that cannot be encoded fails its records alone
                    window.release()
                    self._traces_failed(traces_to_send[start:], e)
                    _settle(sum(entry.total for entry in entries[start:]))
                    break
                start = start_next
                sends.append(asyncio.ensure_future(send(body)))
                del body
            await asyncio.gather(*sends)
        finally:
            for pending in sends:
                pending.cancel()

    async def _send_trace_body_once(self, route: _Route, body: _Body, traces: list[dict[str, Any]]) -> None:
        sent = [traces[i] for i in body.records]
        total_spans = sum(len(t.get("spans", [])) for t in sent)
        try:
            response = await self._send_body_retrying(route, body)
            response.raise_for_status()
            self._add_exported(len(sent) + total_spans)
            logger.debug(f"Exported {len(sent)} traces with {total_spans} spans")
        except httpx.HTTPStatusError as e:
            if self._shed_by_server(e, {"trace": len(sent), "span": total_spans}):
                pass
            elif (rejection := rejections.rejection_of(e)) is not None:
                subject = f"trace {sent[0].get('trace_id')}" if len(sent) == 1 else f"a batch of {len(sent)} traces"
                self._reject(
                    rejection,
                    subject,
                    {"trace": len(sent), "span": total_spans},
                    f"{_count(len(sent), 'trace')}, {_count(total_spans, 'span')}",
                )
            else:
                self._traces_failed(sent, e)
        except Exception as e:  # noqa: BLE001 — counted and logged; the batch goes on
            self._traces_failed(sent, e)

    def _traces_failed(self, traces: list[dict[str, Any]], error: Exception) -> None:
        total_spans = sum(len(t.get("spans", [])) for t in traces)
        self._log_send_failure(
            "Failed to export traces batch. Records will not be resent (count=%s, traces=%s, spans=%s): %s",
            len(traces) + total_spans,
            len(traces),
            total_spans,
            _export_error_detail(error),
        )
        self._add_errors(len(traces))

    async def _send_trace_starts(self, route: _Route, trace_starts: list[tuple[str, dict[str, Any]]]) -> None:
        for trace_id, start_dict in trace_starts:
            try:
                response = await self._send_json_retrying_async(
                    route, "POST", f"/api/v1/traces/{trace_id}/start", start_dict
                )
                response.raise_for_status()
                self._add_exported(1)
                logger.debug(f"Started trace {trace_id}")
            except Exception as e:
                if self._shed_by_server(e, {"trace_start": 1}):
                    continue
                if (rejection := rejections.rejection_of(e)) is not None:
                    self._reject(rejection, f"the start of trace {trace_id}", {"trace_start": 1}, "1 trace start")
                    continue
                self._log_send_failure(
                    "Failed to start trace %s. Records will not be resent (count=1): %s",
                    trace_id,
                    _export_error_detail(e),
                )
                self._add_errors(1)

    async def _send_spans(self, route: _Route, spans_by_trace: dict[str, list[dict[str, Any]]]) -> None:
        """Every trace's spans, one trace at a time.

        The serial shape, kept for a caller that already holds a worker and
        wants no further fan-out. ``_flush_batch`` does not use it — it submits
        one ``_send_spans_for_trace`` per trace instead, which is where the
        concurrency comes from.
        """
        for trace_id, span_list in spans_by_trace.items():
            await self._send_spans_for_trace(route, trace_id, span_list)

    async def _send_spans_for_trace(
        self,
        route: _Route,
        trace_id: str,
        span_list: list[dict[str, Any]],
        *,
        folded: collections.Counter[str] | None = None,
        window: asyncio.Semaphore | None = None,
    ) -> None:
        """One trace's spans, in as few requests as ``_REQUEST_BYTES`` allows. The unit of span dispatch.

        Errors are counted per request rather than by the caller, so a request that
        fails costs only its own spans: the trace's other requests, and the other
        traces in the same batch, are unaffected.

        Encodes one body at a time, and at most the lane's ``max_export_workers`` ahead
        of the requests that send them, so a one-trace backlog never holds its whole
        encoded copy beside the records.
        """
        path = f"/api/v1/traces/{trace_id}/spans"
        window = window or asyncio.Semaphore(max(1, int(self._config.max_export_workers)))
        sends: list[asyncio.Future[None]] = []

        def settle_spans(indices: tuple[int, ...] | range) -> None:
            # A completed trace owns its embedded spans. Only independently queued
            # spans folded into it have queue entries of their own.
            _settle(len(indices) if folded is None else sum(folded[str(span_list[i].get("span_id"))] for i in indices))

        async def send(body: _Body) -> None:
            try:
                await self._send_span_body(route, trace_id, body)
                settle_spans(body.records)
            finally:
                window.release()

        start, carried = 0, None
        try:
            while start < len(span_list):
                await window.acquire()
                try:
                    body, start_next, carried = await self._encode(
                        route, _encode_next_spans, path, span_list, start, carried
                    )
                except Exception as e:  # noqa: BLE001 — a body that cannot be encoded fails its spans alone
                    window.release()
                    self._spans_failed(trace_id, len(span_list) - start, e)
                    settle_spans(range(start, len(span_list)))
                    break
                start = start_next
                sends.append(asyncio.ensure_future(send(body)))
                del body
            await asyncio.gather(*sends)
        finally:
            for pending in sends:
                pending.cancel()

    async def _send_span_body(self, route: _Route, trace_id: str, body: _Body) -> None:
        count = len(body.records)
        try:
            response = await self._send_body_retrying(route, body)
            response.raise_for_status()
            self._add_exported(count)
            logger.debug(f"Exported {count} spans for trace {trace_id}")
        except Exception as e:  # noqa: BLE001 — counted and logged; the batch goes on
            if self._shed_by_server(e, {"span": count}):
                return
            if (rejection := rejections.rejection_of(e)) is not None:
                self._reject(rejection, f"the spans of trace {trace_id}", {"span": count}, _count(count, "span"))
                return
            self._spans_failed(trace_id, count, e)

    def _shed_by_server(self, error: BaseException, drops: dict[str, int]) -> bool:
        """Count final 429s as drops. Exhausted retries raise ExportRetriesExhausted instead."""
        if not (isinstance(error, httpx.HTTPStatusError) and error.response.status_code == _SHED_STATUS):
            return False
        for kind, count in drops.items():
            if count:
                self._record_drop(kind, "server_shed", count=count)
        return True

    def _spans_failed(self, trace_id: str, count: int, error: Exception) -> None:
        self._log_send_failure(
            "Failed to export spans for trace %s. Records will not be resent (count=%s): %s",
            trace_id,
            count,
            _export_error_detail(error),
        )
        self._add_errors(count)

    async def _send_trace_finalizes(self, route: _Route, trace_finalizes: list[tuple[str, dict[str, Any]]]) -> None:
        for trace_id, finalize_dict in trace_finalizes:
            try:
                response = await self._send_json_retrying_async(
                    route, "POST", f"/api/v1/traces/{trace_id}/finalize", finalize_dict
                )
                response.raise_for_status()
                self._add_exported(1)
                logger.debug(f"Finalized trace {trace_id}")
            except Exception as e:
                if self._shed_by_server(e, {"trace_finalize": 1}):
                    continue
                if (rejection := rejections.rejection_of(e)) is not None:
                    self._reject(
                        rejection, f"the finalize of trace {trace_id}", {"trace_finalize": 1}, "1 trace finalize"
                    )
                    continue
                self._log_send_failure(
                    "Failed to finalize trace %s. Records will not be resent (count=1): %s",
                    trace_id,
                    _export_error_detail(e),
                )
                self._add_errors(1)

    async def _send_eval_runs(self, route: _Route, eval_runs_to_send: list[dict[str, Any]]) -> None:
        # Completion is a PATCH to the running record created by the
        # synchronous export_eval_start, keyed by the server-assigned id.
        for eval_run_dict in eval_runs_to_send:
            eval_run_id = str(eval_run_dict.get("eval_run_id"))
            num_examples = len(eval_run_dict.get("examples", []))
            try:
                response = await self._send_json_retrying_async(
                    route, "PATCH", f"/api/v1/evals/{eval_run_id}", eval_run_dict
                )
                response.raise_for_status()
                self._add_exported(1 + num_examples)
                logger.debug(f"Completed eval run {eval_run_id} with {num_examples} examples")
            except Exception as e:
                self._log_send_failure("Failed to complete eval run %s: %s", eval_run_id, e)
                self._add_errors(1)

    async def _send_optimization_progress(
        self,
        route: _Route,
        optimization_progress_to_send: list[tuple[str, OptimizationRunRecord]],
    ) -> None:
        """Send each run's progress, building its payload now.

        This runs only once the update's turn in its run's line comes, after the run's
        previous update has finished. A payload built when the batch was taken would
        repeat what that update was still delivering, such as a proposal's texts.
        """
        for opt_run_id, trk in optimization_progress_to_send:
            if opt_run_id in self._closed_runs:
                continue
            try:
                progress_dict = trk.to_progress_dict()
                response = await self._send_json_retrying_async(
                    route, "PATCH", f"/api/v1/optimizations/{opt_run_id}/progress", progress_dict
                )
                response.raise_for_status()
                # Delivery-acknowledged: only prune what this patch carried now that
                # the PATCH succeeded (2xx, no exception). A failed send falls through
                # to except and leaves it pending, so the next patch carries it again.
                trk.mark_progress_delivered(progress_dict)
                logger.debug(
                    f"Updated optimization progress {opt_run_id}: "
                    f"{progress_dict.get('current_metric_calls')}/{progress_dict.get('max_metric_calls')}"
                )
            except httpx.HTTPStatusError as e:
                closed = closed_run_status(e.response)
                if closed is None:
                    self._log_send_failure("Failed to update optimization progress %s: %s", opt_run_id, e)
                    self._add_errors(1)
                    continue
                # A cancel settles the run while its last progress is in flight: the
                # normal end of a cancelled run's heartbeat. Send the run nothing more.
                self._close_run(opt_run_id)
                logger.info("cmpnd: optimization run %s is %s; stopped sending its progress", opt_run_id, closed)
            except Exception as e:
                self._log_send_failure("Failed to update optimization progress %s: %s", opt_run_id, e)
                self._add_errors(1)


if TYPE_CHECKING:
    # The claim the transport makes, in the only form a checker reads: the HTTP
    # exporter is a sink, so a member renamed in `protocols.py` fails here.
    def _the_batch_exporter_is_a_trace_sink(exporter: BatchExporter) -> TraceSink:  # pyright: ignore[reportUnusedFunction]
        return exporter
