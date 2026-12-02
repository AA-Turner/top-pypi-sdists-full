"""What the ingest transport owes a record it sends, whoever built it.

The SDK's tracker and trace lifecycle are the transport's producers. The transport
reads a run through the structural protocols in `cmpnd_ingest.protocols`, and a trace
as the records of `cmpnd_ingest.trace_records`. Two of its properties are pinned here:

  - **It writes a run to an id the producer already holds, without reserving.** A
    tracker continuing a run its `log_dir` names, and the run's interrupted write,
    address the run they hold, and `export_optimization_start` is that write with a
    reserve in front of it.
  - **A trace's records go out on its routes, on one bounded queue.** A streaming
    trace's start and finalize name the trace in the path, and past the queue's size
    records are dropped and counted rather than held.

Assertions are at the HTTP layer throughout, on the recorded requests.
"""

from __future__ import annotations

import gzip
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator

import httpx
import pytest

from cmpnd.optimizers.tracker import OptimizationTracker
from cmpnd_ingest.exporter_http import BatchExporter
from tests.ingest_conformance import (
    CapturingTransport,
    IngestSpec,
    RecordedRequest,
)

# The reference producer's fixtures, reused rather than copied, so these requests are
# made of the same records the conformance lane validates.
from tests.test_ingest_conformance import _trace, _tracker

RESERVE_PATH = "/api/v1/optimizations/reserve"

# The id a producer already holds, such as the one a run's `log_dir` names. Shaped like
# a real one (`op_…` base62) so the path parameter is validated against the spec's
# pattern rather than against a placeholder.
HELD_RUN_ID = "op_handedtoproducer"
API_KEY = "ck_producerkey"


@dataclass(frozen=True)
class ProducerConfig:
    """`ExporterConfig` without `cmpnd`.

    Spelled out here rather than borrowing `cmpnd.configuration.Config` because that is
    the boundary under test: a producer whose venv cannot supply dspy configures the
    transport with its own object, and the protocols in `cmpnd_ingest.protocols` are what
    make that work with no registration.
    """

    api_key: str = API_KEY
    endpoint: str = "https://ingest.invalid"
    batch_size: int = 100
    flush_interval_seconds: float = 0.05
    max_queue_size: int = 1000
    max_export_workers: int = 4


class RawCapturingTransport(CapturingTransport):
    """`CapturingTransport` plus the bytes, for the claims that are about bytes.

    The base records decoded bodies, which is what the spec is checked against. One
    assertion here is about the serialization itself — that a dict body and the typed
    builder produce the *same* request — and decoded equality cannot see key order, so the
    inflated content is kept alongside. (The gzipped bytes themselves are not comparable:
    a gzip member carries an mtime.)
    """

    def __init__(self) -> None:
        super().__init__()
        self.bodies: list[tuple[str, str, bytes]] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        raw = request.read()
        if request.headers.get("content-encoding") == "gzip":
            raw = gzip.decompress(raw)
        self.bodies.append((request.method.upper(), request.url.path, raw))
        return super().handle_request(request)


@pytest.fixture(scope="module")
def spec() -> IngestSpec:
    return IngestSpec.load()


def _exporter(transport: httpx.BaseTransport, **config: Any) -> BatchExporter:
    """An exporter for the synchronous calls, which need no export thread."""
    return BatchExporter(ProducerConfig(**config), transport=transport)


@contextmanager
def _running(transport: httpx.BaseTransport, **config: Any) -> Iterator[BatchExporter]:
    """An exporter with its background export thread live.

    The queued paths are driven through `start()` + `flush()` rather than by calling
    `_flush_batch` directly, because "the caller is not blocked" is the property under
    test on those paths and only the real loop demonstrates it.
    """
    exporter = BatchExporter(ProducerConfig(**config), transport=transport)
    exporter.start()
    try:
        yield exporter
    finally:
        exporter.shutdown(timeout=10)


def _held_run() -> OptimizationTracker:
    """The reference tracker, holding the run id a `log_dir` would have named."""
    tracker = _tracker()
    tracker.optimization_run_id = HELD_RUN_ID
    return tracker


def _paths(requests: list[RecordedRequest]) -> list[tuple[str, str]]:
    return [(r.method, r.path) for r in requests]


def test_http_timeouts_default_to_thirty_seconds(monkeypatch: pytest.MonkeyPatch) -> None:
    for phase in ("CONNECT", "READ", "WRITE", "POOL"):
        monkeypatch.delenv(f"CMPND_INGEST_{phase}_TIMEOUT_SECONDS", raising=False)
    observed: list[dict[str, float]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        observed.append(request.extensions["timeout"])
        return httpx.Response(200, json={})

    exporter = _exporter(httpx.MockTransport(answer))
    try:
        exporter.export_optimization_run(_held_run())
    finally:
        exporter.shutdown()

    assert observed == [{"connect": 30.0, "read": 30.0, "write": 30.0, "pool": 30.0}]


def test_http_timeouts_apply_to_blocking_and_queued_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both clients use the same process settings for requests to serve."""
    monkeypatch.setenv("CMPND_INGEST_CONNECT_TIMEOUT_SECONDS", "4.5")
    monkeypatch.setenv("CMPND_INGEST_READ_TIMEOUT_SECONDS", "75")
    monkeypatch.setenv("CMPND_INGEST_WRITE_TIMEOUT_SECONDS", "90")
    monkeypatch.setenv("CMPND_INGEST_POOL_TIMEOUT_SECONDS", "6")
    observed: list[tuple[str, dict[str, float]]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        observed.append((request.url.path, request.extensions["timeout"]))
        return httpx.Response(200, json={})

    exporter = _exporter(httpx.MockTransport(answer))
    exporter.export_optimization_run(_held_run())
    exporter.start()
    try:
        exporter.export_trace(_trace().end())
        assert exporter.flush(timeout=10)
    finally:
        exporter.shutdown(timeout=10)

    assert {path for path, _ in observed} == {
        f"/api/v1/optimizations/{HELD_RUN_ID}",
        "/api/v1/traces",
    }
    assert all(timeout == {"connect": 4.5, "read": 75.0, "write": 90.0, "pool": 6.0} for _, timeout in observed)


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "not-a-number"])
def test_invalid_ingest_timeout_fails_before_a_client_starts(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("CMPND_INGEST_READ_TIMEOUT_SECONDS", value)
    with pytest.raises(ValueError, match="CMPND_INGEST_READ_TIMEOUT_SECONDS"):
        _exporter(httpx.MockTransport(lambda _: httpx.Response(200)))


# ---------------------------------------------------------------------------
# Writing a run record to an id the producer holds
# ---------------------------------------------------------------------------


def test_writing_a_run_to_a_held_id_never_reserves(spec: IngestSpec) -> None:
    """The create half of reserve-then-create, on its own.

    A run continued from its `log_dir` already has its id, so writing it must not mint
    another. Exactly one request must leave, and it must address the id the producer
    holds.
    """
    transport = CapturingTransport()
    exporter = _exporter(transport)

    exporter.export_optimization_run(_held_run())

    assert _paths(transport.requests) == [("PUT", f"/api/v1/optimizations/{HELD_RUN_ID}")]
    assert RESERVE_PATH not in [r.path for r in transport.requests]
    spec.validate(transport.requests[0])


def test_shutdown_closes_the_client_the_synchronous_routes_opened() -> None:
    """`shutdown()` has to release what a SYNCHRONOUS caller opened, and it is the only
    thing such a caller ever opens.

    The blocking routes have their own `httpx.Client` (`_sync_http_client`) because they
    run on the caller's thread rather than on the export loop's. A process that only
    writes a run record, such as one whose optimization was interrupted, therefore never
    constructs the background client at all, so closing that one alone would release
    nothing and leave a live connection pool in a process about to report and exit.
    """
    transport = CapturingTransport()
    exporter = _exporter(transport)
    exporter.export_optimization_run(_held_run())
    opened = exporter._sync_client  # pyright: ignore[reportPrivateUsage]
    assert opened is not None and not opened.is_closed, "the synchronous route opened no client to close"

    exporter.shutdown(timeout=0.0)

    assert opened.is_closed, "the client the synchronous route opened outlived the exporter"
    assert exporter._sync_client is None  # pyright: ignore[reportPrivateUsage]


def test_the_held_id_is_stamped_over_whatever_the_body_claimed() -> None:
    """The row the PUT addresses and the row the body claims to be cannot disagree.

    A tracker whose start has not yet stored the reserved id carries none, and
    `export_optimization_start` writes it to the id reserve just named. Trusting the body
    would let that stale value reach serve on a path saying otherwise.
    """
    stale = _tracker()
    assert stale.optimization_run_id is None
    transport = CapturingTransport()

    _exporter(transport).export_optimization_run(stale, run_id=HELD_RUN_ID)

    body = transport.requests[0].body
    assert isinstance(body, dict)
    assert body["optimization_run_id"] == HELD_RUN_ID


# ---------------------------------------------------------------------------
# A trace's routes
# ---------------------------------------------------------------------------


def test_a_streaming_trace_names_itself_in_its_start_and_finalize_paths(spec: IngestSpec) -> None:
    """The streaming trace shape, where the id is in the *path* rather than only in the
    body."""
    builder = _trace(streaming=True)
    transport = CapturingTransport()

    # One shape per flush: a flush dispatches its endpoint groups in parallel, so two
    # shapes emitted together arrive in either order and an ordered assertion over them
    # would be a claim about the thread pool rather than about the producer.
    with _running(transport) as exporter:
        exporter.export_trace_start(builder.start_record())
        assert exporter.flush(timeout=10)
        exporter.export_trace_finalize(builder.end())
        assert exporter.flush(timeout=10)

    assert _paths(transport.requests) == [
        ("POST", f"/api/v1/traces/{builder.trace_id}/start"),
        ("POST", f"/api/v1/traces/{builder.trace_id}/finalize"),
    ]
    for request in transport.requests:
        spec.validate(request)


# ---------------------------------------------------------------------------
# Nothing accumulates
# ---------------------------------------------------------------------------


def test_the_trace_path_is_bounded_by_the_configured_queue() -> None:
    """The transport must not become an unbounded accumulator: past `max_queue_size`,
    records are dropped and counted rather than held."""
    exporter = _exporter(CapturingTransport(), max_queue_size=2)

    for _ in range(5):
        exporter.export_trace(_trace().end())

    assert exporter.health().queue_depth == 2
    assert exporter._dropped_count == 3  # pyright: ignore[reportPrivateUsage]
