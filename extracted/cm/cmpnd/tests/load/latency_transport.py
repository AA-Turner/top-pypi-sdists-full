"""A transport that answers like a server under load, without one.

`BatchExporter(transport=…)` is an existing seam — the ingest-conformance harness
installs a capturing transport through it — so putting a *delaying* transport
there leaves the whole export path intact above the socket: the queue, the
batching, the start/finalize coalescing, the gzip, the retry budget. What the rig
measures is then the exporter's own drain rate, with the server reduced to a
number.

Four latency terms, because the round trip the exporter pays has four:

- `base_ms`, a flat round trip.
- `uplink_mbps`, charged against the bytes actually sent. Without this term a rig
  cannot see payload amplification at all — a 19 MB trace and a 19 KB one would
  cost the same — and payload is the amplifier that dominated the real failure.
  The bytes charged are the *compressed* ones, because gzip is on the export path
  and what leaves the socket is what the link carries. 0 means an infinitely fast
  link, which is what localhost approximates.
- `per_batch_span_us`, charged against the spans *this* request carries. serve
  inserts a span per statement, and measurement puts that near a millisecond a
  span — so this is the dominant server term by a wide margin.
- `per_accumulated_span_us`, charged against the spans the transport has already
  accepted for that trace. serve's `AppendSpans` reprojects the whole trace on
  every append, so its cost rises with accumulated span count; this is that
  slope. Measured, it is under a microsecond — a thousandth of the per-inserted
  cost — which is exactly why the two are separate knobs. Folding them into one
  coefficient would either erase the insert cost or invent a quadratic term a
  thousand times too large.

The two span terms default to 0, which models a server answering in `base_ms`
flat. The server rig measures the real pair.
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field

import httpx


@dataclass
class EndpointTally:
    """What one route was asked to do, and what it cost."""

    requests: int = 0
    bytes_in: int = 0
    seconds: float = 0.0

    def record(self, nbytes: int, seconds: float) -> None:
        self.requests += 1
        self.bytes_in += nbytes
        self.seconds += seconds


class LatencyTransport(httpx.BaseTransport, httpx.AsyncBaseTransport):
    """Records, delays, and answers 2xx. Never reaches a network."""

    def __init__(
        self,
        *,
        base_ms: float = 40.0,
        uplink_mbps: float = 0.0,
        per_batch_span_us: float = 0.0,
        per_accumulated_span_us: float = 0.0,
    ) -> None:
        self._base_s = base_ms / 1000.0
        self._bytes_per_s = uplink_mbps * 125_000 if uplink_mbps > 0 else 0.0
        self._per_batch_span_s = per_batch_span_us / 1_000_000.0
        self._per_accumulated_span_s = per_accumulated_span_us / 1_000_000.0
        self._lock = threading.Lock()
        self.by_route: defaultdict[str, EndpointTally] = defaultdict(EndpointTally)
        # Spans this transport has accepted per trace, which is what the
        # accumulated-cost term is charged against.
        self._spans_seen: defaultdict[str, int] = defaultdict(int)
        # Wall time spent inside a request, summed across concurrent requests. Not
        # the same as the sender's wall clock, because requests overlap, so the rig
        # reports both and does not confuse them.
        self.wire_seconds: float = 0.0

    def _delay_for(self, request: httpx.Request, raw: bytes) -> tuple[str, float]:
        path = request.url.path
        route = _route_of(path)
        delay = self._base_s
        if self._bytes_per_s:
            delay += len(raw) / self._bytes_per_s
        if route == "spans":
            trace = _trace_id_of(path)
            n = _span_count(request, raw)
            with self._lock:
                already = self._spans_seen[trace]
                self._spans_seen[trace] = already + n
            # The inserts, then the reproject. The reproject scans the
            # post-insert set, so it is charged against `already + n`.
            delay += self._per_batch_span_s * n
            delay += self._per_accumulated_span_s * (already + n)
        return route, delay

    def _answer(self, request: httpx.Request, route: str, raw: bytes, elapsed: float) -> httpx.Response:
        with self._lock:
            self.by_route[route].record(len(raw), elapsed)
            self.wire_seconds += elapsed
        status, body = _canned_answer(request.method.upper(), request.url.path)
        return httpx.Response(status, json=body)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        raw = request.read()
        route, delay = self._delay_for(request, raw)
        started = time.perf_counter()
        time.sleep(delay)
        return self._answer(request, route, raw, time.perf_counter() - started)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        """The sender's path: the delay is an await, so requests overlap as on a real wire."""
        raw = await request.aread()
        route, delay = self._delay_for(request, raw)
        started = time.perf_counter()
        await asyncio.sleep(delay)
        return self._answer(request, route, raw, time.perf_counter() - started)

    def snapshot(self) -> dict[str, dict[str, float]]:
        with self._lock:
            return {
                route: {"requests": t.requests, "bytes": t.bytes_in, "seconds": round(t.seconds, 4)}
                for route, t in sorted(self.by_route.items())
            }


def _span_count(request: httpx.Request, raw: bytes) -> int:
    """How many spans this request carries, read from the body it actually sent.

    Gzip is part of the path being measured, so the body may be compressed; a
    request whose count cannot be read falls back to 1 rather than 0, so an
    unreadable body understates the slope instead of erasing it.
    """
    body = raw
    if request.headers.get("content-encoding") == "gzip":
        import gzip

        try:
            body = gzip.decompress(raw)
        except Exception:
            return 1
    try:
        return max(1, len(json.loads(body).get("spans", [])))
    except Exception:
        return 1


def _route_of(path: str) -> str:
    """Collapse a path to its route, so per-trace ids don't fragment the tally."""
    if path.endswith("/spans"):
        return "spans"
    if path.endswith("/start"):
        return "trace_start"
    if path.endswith("/finalize"):
        return "trace_finalize"
    if path.endswith("/batch"):
        return "traces_batch"
    if path == "/api/v1/traces":
        return "traces"
    return path


def _trace_id_of(path: str) -> str:
    parts = [p for p in path.split("/") if p]
    return parts[-2] if len(parts) >= 2 else path


def _canned_answer(method: str, path: str) -> tuple[int, dict[str, object]]:
    """The minimum that keeps the producer running. Nothing here is asserted on."""
    if method == "POST" and path == "/api/v1/optimizations/reserve":
        return 201, {"optimization_run_id": "op_loadtest"}
    if method == "POST" and path == "/api/v1/evals":
        return 202, {"eval_run_id": "ev_loadtest"}
    if path.endswith("/spans"):
        return 200, {"status": "ok", "spans_added": 0}
    if method in {"PUT", "PATCH"}:
        return 200, {}
    return 202, {}


@dataclass
class ShedTransport(httpx.BaseTransport):
    """A transport that 429s a share of span appends, for the backpressure case.

    Unused by the default rig runs. It exists because whether ingest should shed
    under load is an open question, and the exporter already implements the client
    half of a 429: it counts the batch dropped and never re-sends it. Measuring
    what that policy costs a run needs a server that actually says 429.
    """

    inner: LatencyTransport
    shed_every: int = 0
    _seen: int = field(default=0, init=False)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if self.shed_every and request.url.path.endswith("/spans"):
            self._seen += 1
            if self._seen % self.shed_every == 0:
                return httpx.Response(429, json={"error": "ingest buffer full", "retryable": False})
        return self.inner.handle_request(request)
