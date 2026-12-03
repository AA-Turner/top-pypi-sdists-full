"""Server-owned optimization-run ids, minted by a call of their own.

The SDK does not mint ``optimization_run_id`` (CMP-313) and does not create the
run in the same call that mints it (CMP-731). ``tracker.start()`` goes through
the exporter, which **reserves** an id and then **PUT**s the record to it. Both
calls are safe to repeat, and the tests below pin why that is true of each: a
duplicate reserve costs an unused id, and a duplicate PUT converges on the row
already there.
"""

import httpx
import pytest

from tests._exporter_helpers import decode_body

pytest.importorskip("dspy")

from cmpnd.configuration import Config  # noqa: E402
from cmpnd.exporter import BatchExporter  # noqa: E402
from cmpnd.optimizers.gepa_callback import CmpndGEPACallback  # noqa: E402
from cmpnd.optimizers.tracker import OptimizationTracker  # noqa: E402

RESERVE_PATH = "/api/v1/optimizations/reserve"


def _config() -> Config:
    return Config(api_key="test", endpoint="http://localhost:9999")


def _server_minting_exporter(assigned_id="op_SERVERMINTED1", captured=None) -> BatchExporter:
    """An exporter whose serve reserves `assigned_id` and accepts any write to it."""

    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.setdefault("requests", []).append(
                (request.method, request.url.path, decode_body(request) if request.read() else None)
            )
        if request.url.path == RESERVE_PATH:
            return httpx.Response(201, json={"optimization_run_id": assigned_id})
        return httpx.Response(200, json={"optimization_run_id": assigned_id})

    return BatchExporter(_config(), transport=httpx.MockTransport(handler))


def test_export_optimization_start_reserves_then_writes_to_the_reserved_id():
    captured = {}
    exporter = _server_minting_exporter(captured=captured)
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

    assigned = exporter.export_optimization_start(tracker)

    assert assigned == "op_SERVERMINTED1"
    reserve, write = captured["requests"]
    assert reserve[:2] == ("POST", RESERVE_PATH)
    assert write[:2] == ("PUT", "/api/v1/optimizations/op_SERVERMINTED1")
    # The record is written to the id serve minted — never to one the SDK chose,
    # and never with a sentinel standing in for an id that does not exist yet.
    assert write[2]["optimization_run_id"] == "op_SERVERMINTED1"


def test_reserve_carries_the_optimizer_as_a_label():
    """So an unused reservation is legible to whoever finds it, and nothing more:
    the authoritative optimizer_type is the one the create PUT carries."""
    captured = {}
    exporter = _server_minting_exporter(captured=captured)

    exporter.export_optimization_start(OptimizationTracker(optimizer_type="GEPA", program_name="P"))

    reserve = captured["requests"][0]
    assert reserve[2] == {"optimizer_type": "GEPA"}


def test_tracker_does_not_premint_an_id():
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    assert tracker.optimization_run_id is None


def test_tracker_start_adopts_server_id(monkeypatch):
    exporter = _server_minting_exporter(assigned_id="op_ADOPTED00001")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exporter)
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

    tracker.start()

    assert tracker.optimization_run_id == "op_ADOPTED00001"


def test_export_optimization_start_fails_loud_after_retries():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

    with pytest.raises(RuntimeError):
        exporter.export_optimization_start(tracker)


def test_a_reserve_that_returns_no_id_fails_loud():
    """There is no local-id fallback: minting client-side would re-introduce the
    coupling reserve removes, and serve would refuse the write anyway."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={})

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

    with pytest.raises(RuntimeError):
        exporter.export_optimization_start(tracker)


def _counting_exporter(responses):
    """An exporter whose every request returns `responses` in order, counting sends."""
    sent = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return responses[min(len(sent) - 1, len(responses) - 1)]

    exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
    return exporter, sent


class TestReserveIsFreelyRetryable:
    """The behaviour separating identity from creation buys.

    A call that both mints an id and creates a run under it cannot survive a lost
    answer: the id *is* the answer, so a retry produces a second run the caller
    never learns about, and the only safe rule is to refuse every answer that
    cannot prove the write failed. Reserve writes nothing but a reservation, so a
    duplicate costs an unused id — which is why each of the answers below, none of
    which can prove anything, is nonetheless retried here.
    """

    def test_the_servers_own_retryable_is_resent(self, monkeypatch):
        exporter, sent = _counting_exporter(
            [
                httpx.Response(503, json={"error": "insert failed", "retryable": True, "retry_after": 1}),
                httpx.Response(201, json={"optimization_run_id": "op_AFTERBLIP01"}),
                httpx.Response(200, json={}),
            ]
        )
        monkeypatch.setattr(exporter, "_wait_before_retry", lambda _seconds: True)
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

        assert exporter.export_optimization_start(tracker) == "op_AFTERBLIP01"
        assert [r.url.path for r in sent] == [
            RESERVE_PATH,
            RESERVE_PATH,
            "/api/v1/optimizations/op_AFTERBLIP01",
        ]

    def test_a_bare_gateway_status_is_resent(self, monkeypatch):
        """A hop timed out and cannot say whether serve acted. On a mint-and-create
        call that ambiguity is unresolvable and the only safe move is to give up;
        here the worst case is a reservation nobody uses, so the SDK asks again."""
        exporter, sent = _counting_exporter(
            [
                httpx.Response(504, text="gateway timeout"),
                httpx.Response(201, json={"optimization_run_id": "op_AFTERGATEWAY"}),
                httpx.Response(200, json={}),
            ]
        )
        monkeypatch.setattr(exporter, "_wait_before_retry", lambda _seconds: True)
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

        assert exporter.export_optimization_start(tracker) == "op_AFTERGATEWAY"
        assert len([r for r in sent if r.url.path == RESERVE_PATH]) == 2

    def test_a_read_timeout_is_resent(self, monkeypatch):
        """The other one. The bytes went out and the answer was lost, so serve may
        well have minted an id — and an id is a thing that can be thrown away."""
        attempts = []

        def handler(request: httpx.Request) -> httpx.Response:
            attempts.append(request)
            if len(attempts) == 1:
                raise httpx.ReadTimeout("answer never arrived", request=request)
            if request.url.path == RESERVE_PATH:
                return httpx.Response(201, json={"optimization_run_id": "op_AFTERTIMEOUT"})
            return httpx.Response(200, json={})

        exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
        monkeypatch.setattr(exporter, "_wait_before_retry", lambda _seconds: True)
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

        assert exporter.export_optimization_start(tracker) == "op_AFTERTIMEOUT"

    def test_a_4xx_is_not_resent(self):
        """The narrowing that survives, and it is the general one: a client error is
        not transient, so re-sending it is pointless whatever the write's shape."""
        exporter, sent = _counting_exporter([httpx.Response(403, json={"error": "no scope"})])
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

        with pytest.raises(RuntimeError):
            exporter.export_optimization_start(tracker)
        assert len(sent) == 1


class TestALostAnswerCostsAReservationRatherThanARun:
    """The CMP-731 verification: drive the start path against a transport whose
    first answer is committed-then-dropped, and assert exactly one run exists.

    Serve applies the write and the answer is lost on the way back — the one
    failure a client cannot tell from "nothing happened". On a call that mints and
    creates at once there is no good move: give up and lose the run, or retry and
    create a second. Under reserve-then-PUT the dropped answers cost a spare
    reservation and nothing else, because the retried reserve yields a fresh id and
    the retried PUT converges on the row already there.
    """

    @staticmethod
    def _serve_that_drops_its_first_answer():
        """A serve that applies every request and then loses the first reply of each
        kind on the way back — the failure mode a client cannot distinguish from one
        where nothing happened."""
        state = {"runs": {}, "reservations": [], "dropped": set()}
        minted = iter(f"op_MINTED{n:06d}" for n in range(1, 100))

        def handler(request: httpx.Request) -> httpx.Response:
            path = request.url.path
            if path == RESERVE_PATH:
                run_id = next(minted)
                state["reservations"].append(run_id)  # committed, before the answer
                if "reserve" not in state["dropped"]:
                    state["dropped"].add("reserve")
                    raise httpx.ReadTimeout("answer never arrived", request=request)
                return httpx.Response(201, json={"optimization_run_id": run_id})

            run_id = path.rsplit("/", 1)[-1]
            assert run_id in state["reservations"], f"write to an unreserved id {run_id}"
            state["runs"][run_id] = decode_body(request)  # committed, before the answer
            if "put" not in state["dropped"]:
                state["dropped"].add("put")
                raise httpx.ReadTimeout("answer never arrived", request=request)
            return httpx.Response(200, json={"optimization_run_id": run_id})

        return state, handler

    def test_exactly_one_run_exists(self, monkeypatch):
        state, handler = self._serve_that_drops_its_first_answer()
        exporter = BatchExporter(_config(), transport=httpx.MockTransport(handler))
        monkeypatch.setattr(exporter, "_wait_before_retry", lambda _seconds: True)
        tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")

        assigned = exporter.export_optimization_start(tracker)

        assert len(state["runs"]) == 1, f"a lost answer produced {len(state['runs'])} runs: {state['runs']}"
        assert assigned in state["runs"]
        # The cost is an id nobody uses. It is a row with no run behind it, which is
        # inert by construction: serve writes no run for it and no sweep concludes
        # anything about it.
        assert len(state["reservations"]) == 2
        assert set(state["reservations"]) - {assigned} != set(), "the wasted reservation should be visible"


def test_callback_starts_before_propagating_id(monkeypatch):
    """The server-minted id must be what lands on the context/traces, so
    start() has to run BEFORE the id is propagated (the reorder)."""
    exporter = _server_minting_exporter(assigned_id="op_ORDER0000001")
    monkeypatch.setattr("cmpnd.exporter.get_exporter", lambda: exporter)
    seen = {}
    monkeypatch.setattr(
        "cmpnd.context.set_current_optimization_run_id",
        lambda rid: seen.__setitem__("ctx", rid),
    )
    tracker = OptimizationTracker(optimizer_type="GEPA", program_name="P")
    cb = CmpndGEPACallback(trk=tracker)

    cb.on_optimization_start({})

    assert seen["ctx"] == "op_ORDER0000001"


def test_duration_is_absent_until_the_tracker_has_timing():
    from datetime import datetime, timedelta, timezone

    tracker = OptimizationTracker("GEPA", "P")
    start = datetime(2026, 7, 10, 12, 0, tzinfo=timezone.utc)
    tracker.start_time = start
    assert "duration_ms" not in tracker.to_api_dict()
    captured = {}
    exporter = _server_minting_exporter(captured=captured)
    exporter.export_optimization_start(tracker)
    assert "duration_ms" not in captured["requests"][-1][2]

    tracker.end_time = start
    assert tracker.to_api_dict()["duration_ms"] == 0
    exporter.export_optimization_start(tracker)
    assert captured["requests"][-1][2]["duration_ms"] == 0

    tracker.end_time = start + timedelta(seconds=24)
    assert tracker.to_api_dict()["duration_ms"] == 24000
