"""Schedule ticks of the SegmentStream engine and the service's cron route."""

import io
import json
import os
import sys
import tempfile
import threading
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request

os.environ.setdefault("WORKFLOW_LOCAL_DATA_DIR", tempfile.mkdtemp(prefix="engine-workflow-"))

import httpx  # noqa: E402
import pytest  # noqa: E402
from engine_fakes import Children  # noqa: E402

from segmentstream import _deployment_credentials  # noqa: E402
from segmentstream.authoring._options import Engine  # noqa: E402
from segmentstream.authoring._schedules import (  # noqa: E402
    LatestPartitions,
    ScheduleDeclaration,
    next_tick,
)
from segmentstream.engine import orchestration, schedules  # noqa: E402
from segmentstream.engine.core import (  # noqa: E402
    Asset,
    AttemptId,
    DailyCalendar,
    Graph,
    Job,
    Output,
    PlanError,
    StepStarted,
)
from segmentstream.engine.ledger import MemoryLedger, RunPage  # noqa: E402
from segmentstream.engine.project import Project  # noqa: E402
from segmentstream.engine.runner import StepOutcome, StepRequest  # noqa: E402
from segmentstream.engine.runtime import Runtime  # noqa: E402
from segmentstream.engine.service import create_app  # noqa: E402

FIXTURE = json.loads(
    (Path(__file__).resolve().parents[3] / "tests/fixtures/cron-schedules.json").read_text()
)


@pytest.mark.parametrize("case", FIXTURE["ticks"], ids=lambda case: case["name"])
def test_next_tick_follows_the_shared_ticks(case):
    after = datetime.fromisoformat(case["after"].replace("Z", "+00:00"))
    ticks: list[datetime] = []
    for _ in case["expected"]:
        tick = next_tick(case["cron"], case["timezone"], ticks[-1] if ticks else after)
        assert tick is not None
        ticks.append(tick)
    assert ticks == [
        datetime.fromisoformat(tick.replace("Z", "+00:00")) for tick in case["expected"]
    ]


def test_next_tick_refuses_invalid_expressions():
    assert next_tick("*/5 * * * *", "UTC", datetime(2026, 1, 1, tzinfo=UTC)) is None


def graph() -> Graph:
    calendar = DailyCalendar(date(2026, 1, 1), timezone="Europe/Berlin")
    return Graph(
        {
            "bronze/a": Asset("bronze/a", "ingestion", calendar=calendar),
            "gold/c": Asset("gold/c", "model", ("bronze/a",), frozenset({"bronze/a"})),
        },
        jobs={
            "daily": Job("daily", ("bronze/a", "gold/c")),
            "whole": Job("whole", ("gold/c",)),
        },
    )


def declaration(**overrides) -> ScheduleDeclaration:
    values = {
        "name": "morning",
        "job": "daily",
        "cron": "0 6 * * *",
        "timezone": None,
        "partitions": None,
        "description": None,
    }
    values.update(overrides)
    return ScheduleDeclaration(**values)


def test_a_late_call_finds_its_tick_in_the_calendar_timezone():
    # 06:00 in Berlin on 2026-03-10 is 05:00 UTC; the call arrives 40 seconds late.
    now = datetime(2026, 3, 10, 5, 0, 40, tzinfo=UTC)
    tick = schedules.due_tick(graph(), declaration(), now)
    assert tick is not None
    assert tick.at == datetime(2026, 3, 10, 5, 0, tzinfo=UTC)
    assert (tick.start, tick.end) == (date(2026, 3, 9), date(2026, 3, 9))
    # The same tick from a repeated call keeps its run id.
    again = schedules.due_tick(graph(), declaration(), now + timedelta(minutes=20))
    assert again is not None and again.run_id == tick.run_id


def test_calls_outside_a_tick_start_nothing():
    # 05:00 UTC in July is 07:00 in Berlin: the hourly call at minute 0 is not a tick.
    assert (
        schedules.due_tick(graph(), declaration(), datetime(2026, 7, 1, 5, 0, tzinfo=UTC)) is None
    )
    assert schedules.due_tick(graph(), declaration(), datetime(2026, 7, 1, 4, 1, tzinfo=UTC))


def test_windows_follow_the_latest_partitions_and_unpartitioned_jobs_take_none():
    now = datetime(2026, 3, 10, 5, 0, tzinfo=UTC)
    tick = schedules.due_tick(graph(), declaration(partitions=LatestPartitions(3)), now)
    assert tick is not None and (tick.start, tick.end) == (date(2026, 3, 7), date(2026, 3, 9))
    whole = schedules.due_tick(
        graph(), declaration(job="whole", timezone="UTC", cron="0 5 * * *"), now
    )
    assert whole is not None and (whole.start, whole.end) == (None, None)


class Runner:
    async def run(self, request: StepRequest) -> StepOutcome:
        return StepOutcome((Output(request.step.asset, f"acme.{request.step.asset}", 1),))


def runtime(now: datetime) -> Runtime:
    project = Project(Engine.SegmentStream, {}, schedules=(declaration(),))
    return Runtime(MemoryLedger(), Runner(), graph(), project, clock=lambda: now)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_the_schedule_route_starts_one_run_per_tick(monkeypatch):
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    coordinators = Children().coordinators
    monkeypatch.setattr("segmentstream.engine.workflows.starter", coordinators)
    rt = runtime(datetime(2026, 3, 10, 5, 0, 30, tzinfo=UTC))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    ) as client:
        first = await client.get("/api/pipeline/schedules/morning")
        second = await client.post("/api/pipeline/schedules/morning")
        missing = await client.get("/api/pipeline/schedules/evening")
    assert first.status_code == 200, first.text
    started = [run_id for run_id, _ in coordinators.dispatched]
    assert first.json()["runId"] == second.json()["runId"] == started[0]
    assert len(started) == 1
    assert (await rt.ledger.get_run(started[0])).workflow_run_id == coordinators.dispatched[0][1]
    record = await rt.ledger.get_run(started[0])
    assert record is not None and record.job == "daily"
    assert (record.selection.start, record.selection.end) == (date(2026, 3, 9), date(2026, 3, 9))
    assert missing.status_code == 404


@pytest.mark.anyio
async def test_a_ticks_run_lists_its_schedule_and_its_start_as_its_own_read_does(monkeypatch):
    """The platform lists runs from the page of runs: a run a tick started names that tick there,
    and once a step started, when it started. A run started any other way names no schedule."""
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setattr("segmentstream.engine.workflows.starter", Children().coordinators)
    rt = runtime(datetime(2026, 3, 10, 5, 0, 30, tzinfo=UTC))
    tick = {"name": "morning", "scheduledFor": "2026-03-10T05:00:00+00:00"}
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    ) as client:

        async def listed() -> dict[str, dict]:
            response = await client.get("/api/pipeline/runs")
            assert response.status_code == 200, response.text
            return {run["id"]: run for run in response.json()["runs"]}

        scheduled = (await client.get("/api/pipeline/schedules/morning")).json()["runId"]
        manual = await client.post(
            "/api/pipeline/runs",
            json={
                "job": "daily",
                "startDate": "2026-03-08",
                "endDate": "2026-03-08",
                "idempotencyKey": "button-click",
            },
        )
        assert manual.status_code == 202, manual.text
        manual_id = manual.json()["runId"]

        before = await listed()
        assert before[scheduled]["schedule"] == tick
        assert before[scheduled]["startedAt"] is None
        assert before[manual_id]["schedule"] is None

        _, run = await orchestration.load(rt, scheduled)
        [step] = run.ready()
        started = datetime(2026, 3, 10, 5, 0, 31, tzinfo=UTC)
        event = StepStarted(AttemptId(step, 1), started)
        assert await orchestration.record(rt, scheduled, event) is None

        after = await listed()
        read = (await client.get(f"/api/pipeline/runs/{scheduled}")).json()
    assert after[scheduled]["startedAt"] == read["startedAt"] == started.isoformat()
    assert after[scheduled]["schedule"] == read["schedule"] == tick
    assert after[manual_id]["startedAt"] is None


@pytest.mark.anyio
async def test_a_deployed_service_requires_the_cron_secret(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("CRON_SECRET", "s3cret")
    rt = runtime(datetime(2026, 3, 10, 7, 0, tzinfo=UTC))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    ) as client:
        assert (await client.get("/api/pipeline")).status_code == 401
        assert (
            await client.get("/api/pipeline", headers={"authorization": "Bearer wrong"})
        ).status_code == 401
        allowed = await client.get(
            "/api/pipeline/schedules/morning", headers={"authorization": "Bearer s3cret"}
        )
        assert allowed.status_code == 200 and allowed.json()["runId"] is None
        monkeypatch.delenv("CRON_SECRET")
        assert (
            await client.get("/api/pipeline", headers={"authorization": "Bearer "})
        ).status_code == 401


# The platform's pause state


WORKSPACE_ID = "b12c66ab-e5fe-4f13-886e-9029bf89ea48"
SEGMENTSTREAM_URL = "https://segmentstream.example"
CHECK_URL = (
    f"{SEGMENTSTREAM_URL}/api/internal/v1/workspaces/{WORKSPACE_ID}/pipeline/schedules/check"
)
TICKS_URL = (
    f"{SEGMENTSTREAM_URL}/api/internal/v1/workspaces/{WORKSPACE_ID}/pipeline/schedules/ticks"
)
ACTIVE = {"name": "morning", "state": "active"}
CRON = {"authorization": "Bearer s3cret"}
REAL_OPEN = _deployment_credentials._open
#: 06:00 in Berlin on 2026-03-10, 30 seconds late: the tick of `morning` is due.
DUE = datetime(2026, 3, 10, 5, 0, 30, tzinfo=UTC)


class Platform:
    """Answers the service's requests to SegmentStream in order, and records them."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests: list[Request] = []

    def __call__(self, request, timeout, *_: object):
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return json.dumps(reply).encode()


def refusal(status: int, code: str) -> HTTPError:
    body = json.dumps({"error": code, "requestId": "req-1"}).encode()
    return HTTPError(CHECK_URL, status, "refused", {}, io.BytesIO(body))  # type: ignore[arg-type]


@pytest.fixture
def deployed(monkeypatch):
    """A production deployment's service, with the deployment's identity, as its cron calls it."""
    for name, value in {
        "VERCEL_ENV": "production",
        "CRON_SECRET": "s3cret",
        "SEGMENTSTREAM_URL": SEGMENTSTREAM_URL,
        "SEGMENTSTREAM_WORKSPACE_ID": WORKSPACE_ID,
        "SEGMENTSTREAM_ORGANIZATION_ID": "org_acme",
        "VERCEL_OIDC_TOKEN": "oidc-token",
    }.items():
        monkeypatch.setenv(name, value)
    # Without the Vercel SDK, the deployment's OIDC token is the environment's.
    monkeypatch.setitem(sys.modules, "vercel.oidc", None)
    coordinators = Children().coordinators
    monkeypatch.setattr("segmentstream.engine.workflows.starter", coordinators)

    def serve(*replies) -> tuple[Platform, list]:
        platform = Platform(*replies)
        monkeypatch.setattr(_deployment_credentials, "_open", platform)
        return platform, coordinators.dispatched

    return serve


async def call(rt: Runtime, path: str = "/api/pipeline/schedules/morning") -> httpx.Response:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(rt)), base_url="http://engine"
    ) as client:
        return await client.get(path, headers=CRON)


@pytest.mark.anyio
async def test_an_active_schedule_starts_its_tick_with_the_same_run_id(deployed):
    platform, dispatched = deployed(ACTIVE, ACTIVE)
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 200, response.text
    tick = schedules.due_tick(graph(), declaration(), DUE)
    assert tick is not None
    assert response.json()["runId"] == tick.run_id == dispatched[0][0]
    assert len(dispatched) == 1
    request, report = platform.requests
    assert request.full_url == CHECK_URL
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"name": "morning"}
    assert request.get_header("X-segmentstream-runtime-identity") == "oidc-token"
    assert request.get_header("X-segmentstream-organization-id") == "org_acme"
    # Then what became of the tick, which the platform records as the schedule's tick.
    assert report.full_url == TICKS_URL
    assert report.get_method() == "POST"
    assert json.loads(report.data) == {
        "name": "morning",
        "tick": "2026-03-10T05:00:00+00:00",
        "outcome": "started",
        "runId": tick.run_id,
    }
    assert report.get_header("X-segmentstream-runtime-identity") == "oidc-token"


@pytest.mark.anyio
async def test_a_repeated_call_reports_the_same_run_of_the_tick(deployed):
    platform, dispatched = deployed(ACTIVE, ACTIVE, ACTIVE, ACTIVE)
    rt = runtime(DUE)

    first = await call(rt)
    second = await call(rt)

    assert first.json()["runId"] == second.json()["runId"] == dispatched[0][0]
    assert len(dispatched) == 1
    reports = [json.loads(request.data) for request in platform.requests[1::2]]
    assert [report["runId"] for report in reports] == [dispatched[0][0]] * 2


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (PlanError("too_large", "The selection has too many steps."), "too_large"),
        (ValueError("Invalid window."), "ValueError"),
    ],
    ids=["plan error", "value error"],
)
async def test_a_tick_that_fails_to_start_reports_a_machine_reason(
    deployed, monkeypatch, error, reason
):
    platform, dispatched = deployed(ACTIVE, ACTIVE)

    async def refuse(*_: object, **__: object):
        raise error

    monkeypatch.setattr(orchestration, "start_run", refuse)

    response = await call(runtime(DUE))

    assert response.status_code == 422
    assert response.json() == {"detail": str(error)}
    assert dispatched == []
    _, report = platform.requests
    assert report.full_url == TICKS_URL
    # The machine reason only: the error's words stay in the call's answer.
    assert json.loads(report.data) == {
        "name": "morning",
        "tick": "2026-03-10T05:00:00+00:00",
        "outcome": "failed",
        "reason": reason,
    }


@pytest.mark.anyio
async def test_an_unexpected_failure_to_start_is_reported_and_still_raised(deployed, monkeypatch):
    platform, _ = deployed(ACTIVE, ACTIVE)

    async def lose(*_: object, **__: object):
        raise ConnectionResetError("ledger connection lost")

    monkeypatch.setattr(orchestration, "start_run", lose)

    with pytest.raises(ConnectionResetError):
        await call(runtime(DUE))
    assert json.loads(platform.requests[1].data)["reason"] == "ConnectionResetError"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "reply",
    [
        URLError("unreachable"),
        refusal(403, "runtime_value_not_granted"),
        refusal(503, "runtime_credentials_unavailable"),
        {"name": "evening", "state": "active"},
    ],
    ids=["unreachable", "not granted", "unavailable", "invalid answer"],
)
async def test_a_report_that_fails_never_fails_the_started_tick(deployed, reply, capsys):
    platform, dispatched = deployed(ACTIVE, reply)
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 200, response.text
    assert response.json()["runId"] == dispatched[0][0]
    assert len(platform.requests) == 2
    assert (
        "schedule morning tick 2026-03-10T05:00:00+00:00 is not recorded in SegmentStream"
        in capsys.readouterr().err
    )


@pytest.mark.anyio
async def test_a_report_platform_no_longer_records_is_logged(deployed, capsys):
    # Paused between the check and the report: the run started, and the platform records nothing.
    _, dispatched = deployed(ACTIVE, {"name": "morning", "state": "paused"})

    response = await call(runtime(DUE))

    assert response.status_code == 200
    assert response.json()["runId"] == dispatched[0][0]
    assert "is not recorded in SegmentStream, which holds it paused" in capsys.readouterr().err


@pytest.mark.anyio
@pytest.mark.parametrize("state", ["paused", "retired", "unknown", "other_deployment", "later"])
async def test_a_schedule_platform_does_not_hold_active_starts_nothing(deployed, state):
    platform, dispatched = deployed({"name": "morning", "state": state})
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 200, response.text
    assert response.json() == {
        "schedule": "morning",
        "tick": "2026-03-10T05:00:00+00:00",
        "runId": None,
        "reason": state,
    }
    assert dispatched == []
    assert await rt.ledger.list_runs(RunPage(10, None, None, None)) == []
    assert len(platform.requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "reply",
    [
        URLError("unreachable"),
        TimeoutError("timed out"),
        refusal(503, "runtime_credentials_unavailable"),
        refusal(403, "runtime_value_not_granted"),
        refusal(401, "runtime_unauthorized"),
        {"name": "evening", "state": "active"},
        {"name": "morning"},
        {"name": "morning", "state": "Active!"},
        ["active"],
    ],
    ids=[
        "unreachable",
        "timed out",
        "unavailable",
        "not granted",
        "unauthorized",
        "another schedule",
        "no state",
        "invalid state",
        "not an object",
    ],
)
async def test_without_platform_s_answer_nothing_starts_and_the_call_fails(deployed, reply, capsys):
    platform, dispatched = deployed(reply)
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 503
    assert response.json() == {"detail": "schedule_state_unavailable"}
    assert dispatched == []
    assert await rt.ledger.list_runs(RunPage(10, None, None, None)) == []
    assert len(platform.requests) == 1
    assert "schedule morning tick 2026-03-10T05:00:00+00:00 started nothing" in (
        capsys.readouterr().err
    )


@pytest.mark.anyio
async def test_an_invalid_identity_starts_nothing(deployed, monkeypatch):
    platform, dispatched = deployed()
    monkeypatch.setenv("SEGMENTSTREAM_WORKSPACE_ID", "not-a-workspace")

    response = await call(runtime(DUE))

    assert response.status_code == 503
    assert platform.requests == [] and dispatched == []


@pytest.mark.anyio
async def test_a_call_with_no_tick_due_asks_platform_nothing(deployed):
    platform, dispatched = deployed()

    # 07:00 in Berlin: no tick of `morning` within the hour.
    response = await call(runtime(datetime(2026, 3, 10, 7, 0, tzinfo=UTC)))

    assert response.status_code == 200
    assert response.json() == {"schedule": "morning", "runId": None}
    assert platform.requests == [] and dispatched == []


@pytest.mark.anyio
async def test_an_unknown_schedule_asks_platform_nothing(deployed):
    platform, _ = deployed()

    response = await call(runtime(DUE), "/api/pipeline/schedules/evening")

    assert response.status_code == 404
    assert platform.requests == []


@pytest.mark.anyio
async def test_platform_is_asked_on_every_call_so_a_resume_takes_effect_at_once(deployed):
    platform, dispatched = deployed(
        {"name": "morning", "state": "paused"},
        ACTIVE,
        # The resumed call's report of the run it started.
        ACTIVE,
        {"name": "morning", "state": "paused"},
    )
    rt = runtime(DUE)

    paused = await call(rt)
    resumed = await call(rt)
    # The tick's run exists; a pause afterwards starts nothing and leaves it as it is.
    again = await call(rt)

    assert paused.json()["runId"] is None
    assert resumed.json()["runId"] == dispatched[0][0]
    assert again.json()["reason"] == "paused"
    assert len(dispatched) == 1
    # A check on each call, and a report only of the call that started the run.
    assert [request.full_url for request in platform.requests] == [
        CHECK_URL,
        CHECK_URL,
        TICKS_URL,
        CHECK_URL,
    ]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "missing", ["SEGMENTSTREAM_URL", "SEGMENTSTREAM_WORKSPACE_ID", "SEGMENTSTREAM_ORGANIZATION_ID"]
)
async def test_a_deployed_service_missing_part_of_its_identity_starts_nothing(
    deployed, monkeypatch, missing
):
    # It cannot ask the platform, so the schedule's state is unknown: a paused schedule must not
    # fire.
    platform, dispatched = deployed()
    monkeypatch.delenv(missing)

    response = await call(runtime(DUE))

    assert response.status_code == 503
    assert response.json() == {"detail": "schedule_state_unavailable"}
    assert platform.requests == [] and dispatched == []


@pytest.mark.anyio
async def test_a_service_that_is_not_deployed_starts_a_due_tick_without_asking(
    deployed, monkeypatch
):
    # A local or development service: whatever else its environment holds, no cron fires there.
    platform, dispatched = deployed()
    monkeypatch.delenv("VERCEL_ENV")

    response = await call(runtime(DUE))

    assert response.status_code == 200, response.text
    tick = schedules.due_tick(graph(), declaration(), DUE)
    assert tick is not None and response.json()["runId"] == tick.run_id == dispatched[0][0]
    assert platform.requests == []


class Breaking:
    """A refusal's body whose read fails with ``error``."""

    def __init__(self, error: BaseException) -> None:
        self.error = error

    def read(self, *_: object) -> bytes:
        raise self.error

    def close(self) -> None:
        pass


@pytest.fixture
def truncating():
    """A local SegmentStream whose answers break off inside their first chunk."""
    import http.server

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802 - the standard library's name
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.wfile.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                b"Transfer-Encoding: chunked\r\n\r\n40\r\n" + b'{"name": "morning"'
            )
            self.close_connection = True

        def log_message(self, *_: object) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.anyio
async def test_a_truncated_answer_from_platform_starts_nothing_and_fails(
    deployed, monkeypatch, truncating, capsys
):
    _, dispatched = deployed()
    # The platform's answer arrives through the real opener and breaks off.
    monkeypatch.setattr(_deployment_credentials, "_open", REAL_OPEN)
    monkeypatch.setenv("SEGMENTSTREAM_URL", truncating)
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 503
    assert response.json() == {"detail": "schedule_state_unavailable"}
    assert dispatched == []
    assert await rt.ledger.list_runs(RunPage(10, None, None, None)) == []
    assert "temporarily unreachable" in capsys.readouterr().err


@pytest.mark.anyio
@pytest.mark.parametrize("status", [503, 403])
async def test_a_refusal_whose_body_times_out_starts_nothing_and_fails(deployed, status):
    unread = HTTPError(CHECK_URL, status, "refused", {}, Breaking(TimeoutError("timed out")))  # type: ignore[arg-type]
    platform, dispatched = deployed(unread)
    rt = runtime(DUE)

    response = await call(rt)

    assert response.status_code == 503
    assert response.json() == {"detail": "schedule_state_unavailable"}
    assert dispatched == []
    assert await rt.ledger.list_runs(RunPage(10, None, None, None)) == []
    assert len(platform.requests) == 1
