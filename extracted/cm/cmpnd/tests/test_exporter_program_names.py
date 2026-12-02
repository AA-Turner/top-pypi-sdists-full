"""The exporter resolves a trace's program name to a program id before it sends the trace.

A trace can declare the name of its program, or carry a name the SDK generated for a
program its user never named. The name never goes on the wire. The exporter asks serve
for the program's id with ``PUT /api/v1/programs/by-name/{name}``, once per name per
process, and writes the id into each trace body. A generated name resolves exactly as a
declared one does, and its request says ``{"generated": true}``, so the program does not
count toward the plan's program limit. Every test here runs once with each kind of name.
Real exporters and a real ``httpx.MockTransport`` throughout, so the assertions read what
the wire carried.
"""

import json
import logging
import os
import threading
from typing import Any

import httpx
import pytest

from cmpnd import retry
from cmpnd.configuration import Config
from cmpnd.exporter import BatchExporter, ExportItem
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest.bodies import SealedBody, completed_trace_body
from cmpnd_ingest.program_names import ProgramName
from cmpnd_ingest.trace_records import CompletedTrace
from tests._exporter_helpers import WHOLE_TRACE_PATHS, decode_body, decode_records
from tests._lifecycle import start_of

BY_NAME = "/api/v1/programs/by-name/"

# Whether this run of a test gives its traces generated names, set by `naming`.
NAMING = {"generated": False}
# Every Server a test made, so `naming` can read the resolves each one received.
SERVERS: list["Server"] = []


@pytest.fixture(autouse=True, params=["declared", "generated"])
def naming(request, monkeypatch):
    """Run each test with declared names and again with generated ones.

    Afterwards, every resolve the test caused must say which kind of name it asked for:
    ``{"generated": true}`` for a generated name, and no body for a declared one, which
    serve reads as a name a user gave.
    """
    generated = request.param == "generated"
    monkeypatch.setitem(NAMING, "generated", generated)
    SERVERS.clear()
    yield generated
    for server in SERVERS:
        for resolve in server.resolves():
            if generated:
                assert json.loads(resolve.content) == {"generated": True}
            else:
                assert resolve.content == b""


class Server:
    """Answers the by-name route from a script per name, and every other route with 200."""

    def __init__(self, answers: dict[str, list[tuple[int, dict[str, Any]]]] | None = None) -> None:
        self.answers = answers or {}
        self.requests: list[httpx.Request] = []
        self._lock = threading.Lock()
        SERVERS.append(self)

    def handler(self, request: httpx.Request) -> httpx.Response:
        with self._lock:
            self.requests.append(request)
            if request.url.path.startswith(BY_NAME):
                name = request.url.path[len(BY_NAME) :]
                script = self.answers.get(name) or [(201, {"program_id": "p_Default00000", "created": True})]
                status, body = script.pop(0) if len(script) > 1 else script[0]
                return httpx.Response(status, json=body)
        return httpx.Response(200, json={"status": "ok"})

    def resolves(self) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path.startswith(BY_NAME)]

    def bodies_to(self, path: str) -> list[dict]:
        return [decode_body(r) for r in self.requests if r.url.path == path]

    def trace_bodies(self) -> list[dict]:
        """Every trace body sent, start or full, each trace of a batch on its own."""
        bodies: list[dict] = []
        for request in self.requests:
            path = request.url.path
            if path in WHOLE_TRACE_PATHS:
                bodies.extend(decode_records(request))
            elif path.endswith("/start"):
                bodies.append(decode_body(request))
        return bodies


def _config() -> Config:
    return Config(api_key="test", endpoint="http://localhost:9999")


def _exporter(server: Server) -> BatchExporter:
    config = _config()
    exporter = BatchExporter(config, transport=httpx.MockTransport(server.handler))
    # Record backoff waits instead of sleeping them, so a full retry budget costs nothing.
    exporter._wait_before_retry = lambda seconds: not exporter._shutdown.is_set()

    async def _no_wait(seconds: float) -> bool:
        return not exporter._shutdown.is_set()

    exporter._wait_before_retry_async = _no_wait
    return exporter


def _trace(
    name: str | None = "trend-spotter",
    program_id: str | None = None,
    generated_name: str | None = None,
) -> CompletedTrace:
    """A finished trace whose program is ``name``, declared or generated as `naming` says."""
    generated = NAMING["generated"]
    draft = TraceDraft(
        module_class="TrendSpotter",
        program_id=program_id,
        declared_name=None if generated else name,
        generated_name=generated_name or (name if generated else None),
    )
    return draft.start().end()


def _full(exporter: BatchExporter, trace: CompletedTrace) -> None:
    exporter.export_trace(trace)


def _flush(exporter: BatchExporter) -> None:
    exporter._flush_batch(exporter._drain_pending())


# ---------------------------------------------------------------------------
# Resolving
# ---------------------------------------------------------------------------


def test_many_traces_with_one_name_resolve_once():
    server = Server({"trend-spotter": [(201, {"program_id": "p_TrendSpot001", "created": True})]})
    exporter = _exporter(server)

    for _ in range(5):
        _full(exporter, _trace())
    _flush(exporter)
    for _ in range(3):
        _full(exporter, _trace())
    _flush(exporter)

    assert [r.method for r in server.resolves()] == ["PUT"]
    assert server.resolves()[0].url.path == BY_NAME + "trend-spotter"
    bodies = server.trace_bodies()
    assert len(bodies) == 8
    assert {body["started_fact"]["program_id"] for body in bodies} == {"p_TrendSpot001"}


def test_each_name_resolves_to_its_own_id():
    server = Server(
        {
            "trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})],
            "summarizer": [(201, {"program_id": "p_Summarize01", "created": True})],
        }
    )
    exporter = _exporter(server)

    _full(exporter, _trace("trend-spotter"))
    _full(exporter, _trace("summarizer"))
    _flush(exporter)

    assert sorted(r.url.path for r in server.resolves()) == [BY_NAME + "summarizer", BY_NAME + "trend-spotter"]
    assert sorted(body["started_fact"]["program_id"] for body in server.trace_bodies()) == [
        "p_Summarize01",
        "p_TrendSpot001",
    ]


def test_the_id_goes_in_the_started_fact_too():
    """Serve refuses a trace whose started fact changes between sends, so the id the
    exporter writes into the fact must be the same in every body."""
    server = Server({"trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})]})
    exporter = _exporter(server)

    trace = _trace()
    exporter.export_trace_start(start_of(trace))
    _flush(exporter)
    exporter.export_trace(trace)
    _flush(exporter)

    start, full = server.trace_bodies()
    assert start["started_fact"]["program_id"] == full["started_fact"]["program_id"] == "p_TrendSpot001"
    assert start["started_fact"]["program_id"] == "p_TrendSpot001"
    assert start["started_fact"] == full["started_fact"]


def test_a_start_and_its_full_body_in_one_flush_still_coalesce():
    """The exporter drops a start whose full body ships in the same flush. That check
    compares the started facts, so it must see them after the id is written."""
    server = Server({"trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})]})
    exporter = _exporter(server)

    trace = _trace()
    exporter.export_trace_start(start_of(trace))
    exporter.export_trace(trace)
    _flush(exporter)

    assert [r.url.path for r in server.requests if "/start" in r.url.path] == []
    (full,) = server.trace_bodies()
    assert full["started_fact"]["program_id"] == "p_TrendSpot001"


def test_the_finalize_body_carries_no_id():
    server = Server({"trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})]})
    exporter = _exporter(server)

    trace = _trace()
    exporter.export_trace_start(start_of(trace))
    _flush(exporter)
    exporter.export_trace_finalize(trace)
    _flush(exporter)

    (finalize,) = [decode_body(r) for r in server.requests if r.url.path.endswith("/finalize")]
    assert "program_id" not in finalize


def test_the_name_never_goes_on_the_wire():
    server = Server()
    exporter = _exporter(server)

    trace = _trace()
    exporter.export_trace_start(start_of(trace))
    exporter.export_trace_finalize(trace)
    _full(exporter, _trace())
    _flush(exporter)

    for request in server.requests:
        if request.content and not request.url.path.startswith(BY_NAME):
            sent = str(decode_body(request))
            assert "declared_name" not in sent
            assert "generated_name" not in sent
            assert "trend-spotter" not in sent


def test_a_trace_that_already_has_an_id_is_not_resolved():
    """A worker gives a deployment's traces their id directly, and that id stands."""
    server = Server()
    exporter = _exporter(server)

    _full(exporter, _trace(program_id="p_Deployment1"))
    _flush(exporter)

    assert server.resolves() == []
    (body,) = server.trace_bodies()
    assert body["started_fact"]["program_id"] == "p_Deployment1"


def test_a_trace_without_a_name_is_not_resolved():
    server = Server()
    exporter = _exporter(server)

    _full(exporter, _trace(name=None))
    _flush(exporter)

    assert server.resolves() == []
    (body,) = server.trace_bodies()
    assert "program_id" not in body["started_fact"]


def test_a_name_is_escaped_in_the_path():
    server = Server()
    exporter = _exporter(server)

    _full(exporter, _trace("My.Program_2"))
    _flush(exporter)

    (resolve,) = server.resolves()
    assert resolve.url.raw_path == b"/api/v1/programs/by-name/My.Program_2"


# ---------------------------------------------------------------------------
# Failure
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (405, {"error": "method not allowed"}),  # self-host release 2026-001 has no names
        (404, {"error": "not found"}),
        (409, {"error": "this name belongs to a purged program"}),
        (422, {"error": "a program name must start with a letter or digit"}),
        (403, {"error": "a run key cannot resolve program names"}),
    ],
)
def test_a_refusal_sends_without_an_id_and_warns_once(status, body, caplog):
    server = Server({"trend-spotter": [(status, body)]})
    exporter = _exporter(server)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        _full(exporter, _trace())
        _flush(exporter)
        _full(exporter, _trace())
        _flush(exporter)

    # A refusal settles the name for the life of the process.
    assert len(server.resolves()) == 1
    assert all("program_id" not in body["started_fact"] for body in server.trace_bodies())
    assert len(server.trace_bodies()) == 2
    warnings = [r for r in caplog.records if "trend-spotter" in r.getMessage()]
    assert len(warnings) == 1
    assert exporter._error_count == 0


def test_the_405_warning_says_the_server_has_no_program_names(caplog):
    server = Server({"trend-spotter": [(405, {"error": "method not allowed"})]})
    exporter = _exporter(server)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        _full(exporter, _trace())
        _flush(exporter)

    assert "has no program names" in caplog.text


def test_an_outage_sends_without_an_id_and_tries_again_for_later_traces(caplog):
    server = Server({"trend-spotter": [(503, {"error": "unavailable"})]})
    exporter = _exporter(server)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        _full(exporter, _trace())
        _flush(exporter)
        _full(exporter, _trace())
        _flush(exporter)

    # Each batch spends the retry budget once, and the name is never settled.
    assert len(server.resolves()) > 2
    assert all("program_id" not in body["started_fact"] for body in server.trace_bodies())
    assert len([r for r in caplog.records if "trend-spotter" in r.getMessage()]) == 1

    server.answers["trend-spotter"] = [(200, {"program_id": "p_TrendSpot001", "created": False})]
    _full(exporter, _trace())
    _flush(exporter)

    assert server.trace_bodies()[-1]["started_fact"]["program_id"] == "p_TrendSpot001"


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (429, {"error": "too many requests"}),
        (500, {"error": "resolve failed"}),  # a plain 500, with no retryable flag
        (503, {"error": "unavailable"}),
    ],
)
def test_a_brief_failure_is_retried_within_the_batch(status, body):
    """A resolve that fails briefly and then answers sends the batch with its id. The
    data sends never retry a 429 or a plain 500, but a lost resolve costs a trace its
    program link for good, and a repeated get-or-create cannot allocate twice."""
    server = Server(
        {"trend-spotter": [(status, body), (status, body), (200, {"program_id": "p_TrendSpot001", "created": False})]}
    )
    exporter = _exporter(server)

    _full(exporter, _trace())
    _flush(exporter)

    assert len(server.resolves()) == 3
    (trace_body,) = server.trace_bodies()
    assert trace_body["started_fact"]["program_id"] == "p_TrendSpot001"


def test_the_names_in_a_batch_share_one_retry_budget(caplog):
    """An outage delays a batch by one budget, not by one budget per new name in it."""
    server = Server({name: [(503, {"error": "unavailable"})] for name in ("alpha", "beta", "gamma")})
    exporter = _exporter(server)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        for name in ("alpha", "beta", "gamma"):
            _full(exporter, _trace(name))
        _flush(exporter)

    assert len(server.resolves()) == retry.MAX_ATTEMPTS
    assert all("program_id" not in body["started_fact"] for body in server.trace_bodies())
    for name in ("alpha", "beta", "gamma"):
        assert len([r for r in caplog.records if repr(name) in r.getMessage()]) == 1

    for name in ("alpha", "beta", "gamma"):
        server.answers[name] = [(200, {"program_id": f"p_{name.title():0<11}", "created": False})]
        _full(exporter, _trace(name))
    _flush(exporter)

    assert sorted(body["started_fact"].get("program_id") for body in server.trace_bodies()[-3:]) == [
        "p_Alpha000000",
        "p_Beta0000000",
        "p_Gamma000000",
    ]


def test_a_trace_started_during_an_outage_keeps_no_id_after_it_ends():
    """A trace's started fact may not change between sends, so a trace whose start went
    without an id sends its full body without one too, even once the name resolves."""
    server = Server({"trend-spotter": [(503, {"error": "unavailable"})]})
    exporter = _exporter(server)

    trace = _trace()
    exporter.export_trace_start(start_of(trace))
    _flush(exporter)

    server.answers["trend-spotter"] = [(200, {"program_id": "p_TrendSpot001", "created": False})]
    exporter.export_trace(trace)
    _full(exporter, _trace())
    _flush(exporter)

    start, full, other = server.trace_bodies()
    assert "program_id" not in start["started_fact"]
    assert "program_id" not in full["started_fact"]
    assert full["started_fact"] == start["started_fact"]
    assert other["started_fact"]["program_id"] == "p_TrendSpot001"


def test_an_answer_without_a_program_id_sends_without_one(caplog):
    server = Server({"trend-spotter": [(200, {"name": "trend-spotter"})]})
    exporter = _exporter(server)

    with caplog.at_level(logging.WARNING, logger="cmpnd.exporter"):
        _full(exporter, _trace())
        _flush(exporter)

    assert "program_id" not in server.trace_bodies()[0]["started_fact"]
    assert "trend-spotter" in caplog.text


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


def test_the_exit_flush_resolves_names_still_waiting():
    """A short-lived process pays the resolve inside the flush that runs at exit."""
    server = Server({"trend-spotter": [(201, {"program_id": "p_TrendSpot001", "created": True})]})
    exporter = BatchExporter(_config(), transport=httpx.MockTransport(server.handler))
    exporter.start()

    _full(exporter, _trace())
    exporter.shutdown()

    assert len(server.resolves()) == 1
    (body,) = server.trace_bodies()
    assert body["started_fact"]["program_id"] == "p_TrendSpot001"


def test_a_forked_child_keeps_the_resolved_names():
    """The ids a parent resolved are still right in its child, so the child does not
    ask again. Drives the rebuild a fork triggers, in this process, with no sender
    thread, as a child that has not recorded yet has none."""
    server = Server({"trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})]})
    exporter = BatchExporter(_config(), transport=httpx.MockTransport(server.handler))
    _full(exporter, _trace())
    _flush(exporter)
    exporter._pid = os.getpid() - 1  # as a forked child sees its parent's lane
    _full(exporter, _trace())
    assert exporter._pid == os.getpid()
    _flush(exporter)

    assert len(server.resolves()) == 1
    assert [body["started_fact"]["program_id"] for body in server.trace_bodies()] == [
        "p_TrendSpot001",
        "p_TrendSpot001",
    ]


def test_a_queue_item_defaults_to_no_program_decision():
    item = ExportItem(item_type="trace", data=SealedBody(completed_trace_body(_trace())), timestamp=0.0)
    assert item.export_context is None


def test_a_queue_item_carries_the_traces_name_and_its_kind():
    server = Server()
    exporter = _exporter(server)

    exporter.export_trace(_trace())

    (item,) = exporter._drain_pending()
    assert item.export_context is not None
    assert item.export_context.program_name == ProgramName("trend-spotter", generated=NAMING["generated"])


# ---------------------------------------------------------------------------
# A declared name and a generated one
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("naming", ["declared"], indirect=True)
def test_a_declared_name_wins_over_a_generated_one_on_the_same_trace():
    """The callback generates a name only for a trace that declares none, but a draft
    another producer builds may carry both."""
    server = Server({"trend-spotter": [(200, {"program_id": "p_TrendSpot001", "created": False})]})
    exporter = _exporter(server)

    trace = _trace(generated_name="TrendSpotter-0123456789ab")
    _full(exporter, trace)
    _flush(exporter)

    assert [r.url.path for r in server.resolves()] == [BY_NAME + "trend-spotter"]
    (body,) = server.trace_bodies()
    assert body["started_fact"]["program_id"] == "p_TrendSpot001"


@pytest.mark.parametrize("naming", ["declared"], indirect=True)
def test_a_name_one_trace_declares_and_another_generated_resolves_once_as_declared():
    """Serve gives a name one program, whichever kind of name asked for it. A name that
    a user declared is a user's name, so the batch asks for it as one."""
    server = Server({"TrendSpotter-0123456789ab": [(201, {"program_id": "p_TrendSpot001", "created": True})]})
    exporter = _exporter(server)

    generated = _trace(name=None, generated_name="TrendSpotter-0123456789ab")
    _full(exporter, generated)
    _full(exporter, _trace("TrendSpotter-0123456789ab"))
    _flush(exporter)

    assert len(server.resolves()) == 1
    assert {body["started_fact"]["program_id"] for body in server.trace_bodies()} == {"p_TrendSpot001"}


def test_resolve_program_name_says_whether_the_sdk_generated_the_name():
    """Run records resolve on the caller's thread, through the same answers."""
    server = Server({"trend-spotter": [(201, {"program_id": "p_TrendSpot001", "created": True})]})
    exporter = _exporter(server)

    assert exporter.resolve_program_name("trend-spotter", generated=NAMING["generated"]) == "p_TrendSpot001"
    # The flush reuses the answer.
    _full(exporter, _trace())
    _flush(exporter)

    assert len(server.resolves()) == 1
    assert server.trace_bodies()[0]["started_fact"]["program_id"] == "p_TrendSpot001"
