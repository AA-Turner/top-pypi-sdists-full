"""A trace upload that serve rejects for good reaches the user.

Serve answers a write it will never accept, such as a submission an older SDK built
under a stricter contract, with a 4xx other than 429. The exporter runs in the
background, so the user's program sees no exception. These tests hold the three
signals that replace it: one ``cmpnd.TraceIngestRejectedWarning`` per status and
error code, one ERROR log per rejection, and a ``rejected`` reason in the drop
statistics.

Each test runs a real exporter thread against a local HTTP server, so the answers
the exporter reads are the bytes a server put on a socket.
"""

from __future__ import annotations

import json
import logging
import os
import signal
import threading
import time
import warnings
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from uuid import UUID, uuid4

import pytest

import cmpnd
from cmpnd import configuration, exporter_http, models
from cmpnd_ingest import rejections
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace
from tests._lifecycle import closed_span, completed_trace, lone_span, started_trace

CONTRACT_REFUSAL = {
    "error": "span schema_version must be 1",
    "error_code": "trace_submission_contract",
    "field": "schema_version",
    "fields": ["schema_version"],
    "upgrade": "Upgrade to the current cmpnd SDK/CLI and submit newly emitted telemetry.",
    "retryable": False,
}


@pytest.mark.parametrize("key", ["count", "schema_version", "prompt_schema_version", "release.schema_version"])
def test_bad_tag_value_reports_the_field_without_recommending_an_upgrade(key: str):
    import httpx

    response = httpx.Response(
        422,
        request=httpx.Request("POST", "https://example.test/api/v1/traces"),
        json={
            "error": f"spans[0].tags.{key} must be a string, got 3",
            "error_code": "trace_submission_contract",
            "field": f"spans[0].tags.{key}",
        },
    )
    rejection = rejections.rejection_of(httpx.HTTPStatusError("rejected", request=response.request, response=response))
    assert rejection is not None
    message = rejections.describe(rejection, "trace", "5 records")
    assert f"tags.{key}" in message and "got 3" in message
    assert "Upgrade" not in message


@pytest.mark.parametrize(
    "field", ["schema_version", "[1].schema_version", "spans[2].schema_version", "[1].spans[2].schema_version"]
)
def test_schema_version_contract_paths_recommend_an_upgrade(field: str):
    refusal = rejections.Rejection(
        422, "POST", "/api/v1/traces", "unsupported version", rejections.CONTRACT_ERROR_CODE, field, None
    )
    assert refusal.needs_upgrade


@dataclass
class Answer:
    status: int
    body: dict[str, Any]


@dataclass
class IngestServer:
    """A loopback server that answers every trace route with ``answer``.

    Program-name lookups always succeed, so a rejection the tests see comes from
    the trace route they exercise.
    """

    endpoint: str = ""
    answer: Answer = field(default_factory=lambda: Answer(200, {"status": "ok"}))
    paths: list[str] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)


@contextmanager
def ingest_server(answer: Answer) -> Generator[IngestServer]:
    server_state = IngestServer(answer=answer)

    class Handler(BaseHTTPRequestHandler):
        def _respond(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(length)
            if self.path.startswith("/api/v1/programs/by-name/"):
                status, body = 200, {"program_id": "p_test"}
            else:
                with server_state.lock:
                    server_state.paths.append(self.path)
                status, body = server_state.answer.status, server_state.answer.body
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_POST = _respond
        do_PUT = _respond

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server_state.endpoint = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server_state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture(autouse=True)
def _fresh_warning_state(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(rejections, "_warned", set())
    yield


def _trace(span_count: int = 0) -> CompletedTrace:
    return completed_trace(["predict"] * span_count, module_class="TestProgram")


def _span(trace_id: UUID) -> ClosedSpan:
    return lone_span("predict", models.SpanType.PREDICT, trace_id=trace_id).close()


@contextmanager
def running_exporter(server: IngestServer) -> Generator[exporter_http.BatchExporter]:
    exporter = exporter_http.BatchExporter(configuration.Config(api_key="ck_test", endpoint=server.endpoint))
    exporter.start()
    try:
        yield exporter
    finally:
        exporter.shutdown()


@contextmanager
def exporter_started_after(
    server: IngestServer, path: str
) -> Generator[tuple[exporter_http.BatchExporter, tuple[str, int, dict[str, int]]]]:
    """An exporter that queues ``path``'s records before it starts, so they leave in the
    request they would share under load: a finished trace leaves at once, and two
    traces queued into a running lane can go out one by one."""
    exporter = exporter_http.BatchExporter(configuration.Config(api_key="ck_test", endpoint=server.endpoint))
    expected = _export(exporter, path)
    exporter.start()
    try:
        yield exporter, expected
    finally:
        exporter.shutdown()


def _export(exporter: exporter_http.BatchExporter, path: str) -> tuple[str, int, dict[str, int]]:
    """Queue one record set for ``path`` and return the route, records and drops it should cost."""
    if path == "batch":
        exporter.export_trace(_trace(span_count=1))
        exporter.export_trace(_trace(span_count=2))
        return "/api/v1/traces/batch", 5, {"trace": 2, "span": 3}
    if path == "single":
        exporter.export_trace(_trace(span_count=2))
        return "/api/v1/traces", 3, {"trace": 1, "span": 2}
    trace = started_trace(streaming=True)
    if path == "spans":
        exporter.export_span(closed_span(trace))
        exporter.export_span(closed_span(trace))
        return f"/api/v1/traces/{trace.trace_id}/spans", 2, {"span": 2}
    if path == "start":
        exporter.export_trace_start(trace.start_record())
        return f"/api/v1/traces/{trace.trace_id}/start", 1, {"trace_start": 1}
    if path == "finalize":
        exporter.export_trace_finalize(trace.end())
        return f"/api/v1/traces/{trace.trace_id}/finalize", 1, {"trace_finalize": 1}
    raise AssertionError(path)


EXPORT_PATHS = ["batch", "single", "spans", "start", "finalize"]


def _rejection_warnings(caught: list[warnings.WarningMessage]) -> list[rejections.TraceIngestRejectedWarning]:
    return [w.message for w in caught if isinstance(w.message, rejections.TraceIngestRejectedWarning)]


@pytest.mark.parametrize("path", EXPORT_PATHS)
def test_a_contract_rejection_warns_logs_and_counts_a_rejected_drop(path: str, caplog: pytest.LogCaptureFixture):
    with ingest_server(Answer(422, CONTRACT_REFUSAL)) as server:
        with warnings.catch_warnings(record=True) as caught, caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            warnings.simplefilter("always")
            with exporter_started_after(server, path) as (exporter, (route, records, drops)):
                assert exporter.flush(timeout=10) is False  # drained, and the server refused it
        health = exporter.health()

    assert server.paths == [route]
    assert health.dropped == records
    assert health.dropped_by_reason == {"rejected": records}
    assert health.dropped_by_type == drops
    assert health.errored == 0
    assert health.exported == 0

    [warning] = _rejection_warnings(caught)
    assert isinstance(warning, UserWarning)
    assert warning.status == 422
    assert warning.error == CONTRACT_REFUSAL["error"]
    assert warning.error_code == "trace_submission_contract"
    assert warning.field == "schema_version"
    assert warning.upgrade == CONTRACT_REFUSAL["upgrade"]
    assert warning.dropped == records
    text = str(warning)
    for fact in (
        "422",
        route,
        CONTRACT_REFUSAL["error"],
        "error_code=trace_submission_contract",
        "field=schema_version",
        CONTRACT_REFUSAL["upgrade"],
        "pip install -U cmpnd",
        f"dropped {records} record",
    ):
        assert fact in text

    errors = [r for r in caplog.records if r.levelno == logging.ERROR and r.name == "cmpnd.exporter"]
    assert [r.getMessage() for r in errors] == [text]
    assert all(r.exc_info is None for r in errors)


def test_the_warning_appears_once_per_status_and_error_code(caplog: pytest.LogCaptureFixture):
    with ingest_server(Answer(422, CONTRACT_REFUSAL)) as server, running_exporter(server) as exporter:
        with warnings.catch_warnings(record=True) as caught, caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            warnings.simplefilter("always")
            for _ in range(3):
                exporter.export_trace(_trace())
                assert exporter.flush(timeout=10) is False  # drained, and the server refused it
            assert len(_rejection_warnings(caught)) == 1

            server.answer = Answer(403, {"error": "this API key cannot write traces"})
            exporter.export_trace(_trace())
            assert exporter.flush(timeout=10) is False  # drained, and the server refused it
            exporter.export_trace(_trace())
            assert exporter.flush(timeout=10) is False  # drained, and the server refused it
        health = exporter.health()

    [contract, forbidden] = _rejection_warnings(caught)
    assert contract.error_code == "trace_submission_contract"
    assert forbidden.status == 403
    assert forbidden.error_code is None
    assert forbidden.field is None
    assert forbidden.upgrade is None
    assert "this API key cannot write traces" in str(forbidden)
    assert "pip install" not in str(forbidden)
    # Every rejection still logs, so the log holds the full count.
    assert len([r for r in caplog.records if r.levelno == logging.ERROR]) == 5
    assert health.dropped_by_reason == {"rejected": 5}


@pytest.mark.parametrize(
    ("status", "reason"),
    [(429, "server_shed"), (500, None)],
)
def test_backpressure_and_server_faults_keep_their_handling(status: int, reason: str | None):
    body = {"error": "budget spent", "error_code": "run_key_budget", "retryable": False}
    with ingest_server(Answer(status, body)) as server, running_exporter(server) as exporter:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            exporter.export_trace(_trace())
            assert exporter.flush(timeout=10) is False  # drained, and the server refused it
        health = exporter.health()

    assert _rejection_warnings(caught) == []
    assert "rejected" not in health.dropped_by_reason
    if reason is None:
        assert health.errored == 1
        assert health.dropped == 0
    else:
        assert health.dropped_by_reason == {reason: 1}
        assert health.errored == 0


@pytest.mark.parametrize("path", EXPORT_PATHS)
def test_a_429_on_any_trace_route_counts_a_server_shed_drop(path: str):
    """The server sheds load with a 429 on every route, so every route counts it alike."""
    body = {"error": "ingest is shedding load", "retryable": False}
    with ingest_server(Answer(429, body)) as server, running_exporter(server) as exporter:
        _, records, drops = _export(exporter, path)
        assert exporter.flush(timeout=10) is False  # drained, and the server shed it
        health = exporter.health()

    assert health.dropped_by_reason == {"server_shed": records}
    assert health.dropped_by_type == drops
    assert health.errored == 0


def test_an_outage_logs_its_first_failure_at_once_and_then_a_running_count(caplog: pytest.LogCaptureFixture):
    """Fifty traces' spans against a failing server made fifty ERROR lines. The first
    failure logs at once, and the rest are counted and reported together."""
    with ingest_server(Answer(500, {"error": "down"})) as server, running_exporter(server) as exporter:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            for _ in range(50):
                exporter.export_span(_span(uuid4()))
            assert exporter.flush(timeout=10) is False
            during = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
            exporter.shutdown()
            after = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR][len(during) :]
        health = exporter.health()

    assert health.errored == 50
    assert len(during) == 1, during
    assert len(after) == 1 and "49 more" in after[0], after


def test_a_warning_filter_set_to_error_never_reaches_the_program():
    """A user who turns warnings into errors still gets the drop counted and logged."""
    with ingest_server(Answer(422, CONTRACT_REFUSAL)) as server, running_exporter(server) as exporter:
        with warnings.catch_warnings():
            warnings.simplefilter("error", rejections.TraceIngestRejectedWarning)
            exporter.export_trace(_trace())
            assert exporter.flush(timeout=10) is False  # drained, and the server refused it
        health = exporter.health()

    assert health.dropped_by_reason == {"rejected": 1}
    assert health.errored == 0


def test_a_hostile_error_body_is_bounded_and_escaped(caplog: pytest.LogCaptureFixture):
    body = {"error": "bad\nforged log\r\x1b[31m" + "x" * 5000, "error_code": {"nested": "private detail"}}
    with ingest_server(Answer(400, body)) as server, running_exporter(server) as exporter:
        with warnings.catch_warnings(record=True) as caught, caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            warnings.simplefilter("always")
            exporter.export_trace(_trace())
            assert exporter.flush(timeout=10) is False  # drained, and the server refused it

    [warning] = _rejection_warnings(caught)
    text = str(warning)
    assert warning.error_code is None
    assert len(text) < 2000
    assert "\nforged log" not in text
    assert "\x1b" not in text
    assert "private detail" not in text
    assert [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR] == [text]


def test_the_warning_class_is_public():
    assert cmpnd.TraceIngestRejectedWarning is rejections.TraceIngestRejectedWarning
    assert "TraceIngestRejectedWarning" in cmpnd.__all__
    assert issubclass(cmpnd.TraceIngestRejectedWarning, UserWarning)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs os.fork")
def test_a_child_forked_while_another_thread_holds_the_lock_still_warns() -> None:
    """A fork copies a held lock, and the thread that holds it does not exist in the
    child. Without a reset, the child's first rejection would block its exporter."""
    held, release = threading.Event(), threading.Event()

    def hold_the_lock() -> None:
        with rejections._lock():
            held.set()
            release.wait()

    holder = threading.Thread(target=hold_the_lock)
    holder.start()
    assert held.wait(timeout=5)
    rejection = rejections.Rejection(422, "POST", "/api/v1/traces", "refused", "some_code", None, None)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            pid = os.fork()
        if pid == 0:  # the child
            code = 1
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    rejections.warn_once(rejection, "refused", dropped=1)
                code = 0 if len(caught) == 1 else 2
            finally:
                os._exit(code)
        deadline = time.monotonic() + 5
        while True:
            done, status = os.waitpid(pid, os.WNOHANG)
            if done:
                break
            if time.monotonic() > deadline:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                pytest.fail("the forked child blocked on the lock it inherited held")
            time.sleep(0.01)
        assert os.waitstatus_to_exitcode(status) == 0
    finally:
        release.set()
        holder.join(timeout=5)
