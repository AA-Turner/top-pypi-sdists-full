"""The engine's platform events: what a job run's outcome sends, and how one delivery ends."""

import json
from datetime import UTC, datetime

import httpx
import pytest

from segmentstream._ontology_credentials import OntologyCredentials
from segmentstream.engine import platform_events
from segmentstream.engine.core import Plan, Run, RunState, StepState
from segmentstream.engine.core._plan import Selection
from segmentstream.engine.core._run import StepStatus
from segmentstream.engine.ledger import RunRecord

RUN_ID = "0195f0d4-0000-7000-8000-00000000a001"
RECORDED = datetime(2026, 12, 11, 10, 0, 0, 123456, tzinfo=UTC)


def record(job: str | None = "nightly_import") -> RunRecord:
    return RunRecord(
        id=RUN_ID,
        selection=Selection(("orders",)),
        created_at=RECORDED,
        job=job,
        updated_at=RECORDED,
    )


def run(state: RunState, **steps: StepState) -> Run:
    return Run(
        RUN_ID,
        Plan((), ()),
        steps={step: StepStatus(state=status) for step, status in steps.items()},
        state=state,
    )


def test_an_events_id_is_derived_from_its_type_and_run_as_backend_next_derives_one():
    # The value backend-next's platformEventId gives for the same type and id.
    assert platform_events.event_id("job_run.failed", RUN_ID) == (
        "e7e82434-c6e8-6f6a-b827-e143bebb919c"
    )
    assert platform_events.event_id("job_run.succeeded", RUN_ID) != platform_events.event_id(
        "job_run.failed", RUN_ID
    )


def test_a_succeeded_job_run_sends_its_run_and_job():
    assert platform_events.run_event(
        record(), run(RunState.SUCCEEDED, orders=StepState.SUCCEEDED)
    ) == {
        "id": platform_events.event_id("job_run.succeeded", RUN_ID),
        "type": "job_run.succeeded",
        "at": "2026-12-11T10:00:00.123Z",
        "run": {"id": RUN_ID, "job": "nightly_import"},
    }


def test_a_failed_job_run_names_its_failed_steps_in_plan_order_and_nothing_else():
    event = platform_events.run_event(
        record(),
        run(
            RunState.FAILED,
            orders=StepState.FAILED,
            customers=StepState.SUCCEEDED,
            orders_daily=StepState.CANCELLED,
            refunds=StepState.FAILED,
        ),
    )
    assert event is not None
    assert event["type"] == "job_run.failed"
    assert event["failure"] == {"code": "pipeline_step_failed", "steps": ["orders", "refunds"]}


@pytest.mark.parametrize("state", [RunState.CANCELLED, RunState.RUNNING, RunState.CANCELLING])
def test_a_run_that_was_cancelled_or_has_not_ended_sends_nothing(state):
    assert platform_events.run_event(record(), run(state)) is None


def test_a_run_of_assets_outside_a_job_sends_nothing():
    assert platform_events.run_event(record(job=None), run(RunState.FAILED)) is None


@pytest.mark.parametrize(
    ("status", "outcome"),
    [
        (202, "delivered"),
        (200, "delivered"),
        (None, "retry"),
        (408, "retry"),
        (429, "retry"),
        (500, "retry"),
        (503, "retry"),
        (400, "refused"),
        (401, "refused"),
        (403, "refused"),
        (422, "refused"),
    ],
)
def test_an_answer_is_final_unless_another_try_may_succeed(status, outcome):
    assert platform_events.delivery(status) == outcome


class Provider:
    def __init__(self, failure: Exception | None = None) -> None:
        self.failure = failure

    def get_ontology_credentials(self) -> OntologyCredentials:
        if self.failure is not None:
            raise self.failure
        return OntologyCredentials("https://acme.example/", "workload-token")


EVENT = {
    "id": platform_events.event_id("job_run.failed", RUN_ID),
    "type": "job_run.failed",
    "at": "2026-12-11T10:00:00.123Z",
    "run": {"id": RUN_ID, "job": "nightly_import"},
    "failure": {"code": "pipeline_step_failed", "steps": ["orders"]},
}


def test_a_delivery_posts_the_event_to_the_workspaces_events_route_with_the_engines_token():
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(202, json={"runs": [], "skipped": []})

    outcome = platform_events._post(EVENT, Provider(), httpx.MockTransport(answer))
    assert outcome == "delivered"
    (request,) = requests
    assert (request.method, str(request.url)) == (
        "POST",
        "https://acme.example/api/ontology/workflows/events",
    )
    assert request.headers["authorization"] == "Bearer workload-token"
    assert json.loads(request.content) == {"event": EVENT}


def test_a_delivery_that_fails_to_get_its_token_or_an_answer_is_worth_another_try(caplog):
    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    assert platform_events._post(EVENT, Provider(RuntimeError("no token"))) == "retry"
    assert platform_events._post(EVENT, Provider(), httpx.MockTransport(broken)) == "retry"
    assert "workload-token" not in caplog.text
    assert (
        platform_events._post(
            EVENT, Provider(), httpx.MockTransport(lambda request: httpx.Response(503))
        )
        == "retry"
    )
    assert (
        platform_events._post(
            EVENT, Provider(), httpx.MockTransport(lambda request: httpx.Response(403))
        )
        == "refused"
    )


@pytest.mark.anyio
async def test_an_engine_that_is_not_deployed_sends_nothing(monkeypatch):
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    assert await platform_events.platform_deliver_event(EVENT) == "skipped"


@pytest.mark.anyio
@pytest.mark.parametrize("environment", [None, "preview", "development"])
async def test_only_a_production_engine_reports_its_runs(monkeypatch, environment):
    if environment is None:
        monkeypatch.delenv("VERCEL_ENV", raising=False)
    else:
        monkeypatch.setenv("VERCEL_ENV", environment)
    monkeypatch.setattr(platform_events, "_report", lambda event: pytest.fail("reported"))
    assert await platform_events.platform_report_outcome(EVENT) == "skipped"


class Identity:
    """A deployment identity whose report answers with ``outcome``: None, or an error to raise."""

    def __init__(self, outcome: Exception | None = None) -> None:
        self.outcome = outcome
        self.posts: list[tuple[str, dict[str, object]]] = []

    def post(self, path: str, *, body: bytes = b"{}", **_: object) -> object:
        self.posts.append((path, json.loads(body)))
        if self.outcome is not None:
            raise self.outcome
        return {}


def test_a_report_says_what_came_of_it(caplog):
    from segmentstream._deployment_credentials import (
        RuntimeValueNotGrantedError,
        SegmentStreamUnavailableError,
    )

    reported = Identity()
    assert platform_events._report(EVENT, reported) == "delivered"
    assert reported.posts == [("/pipeline/runs/outcomes", {"event": EVENT})]
    unavailable = Identity(
        SegmentStreamUnavailableError("SegmentStream is unavailable (503, request req-1).")
    )
    assert platform_events._report(EVENT, unavailable) == "retry"
    refused = Identity(
        RuntimeValueNotGrantedError("Not granted (403, job_not_deployed, request req-2).")
    )
    assert platform_events._report(EVENT, refused) == "refused"
    # The SDK's own messages keep the reference that finds the platform's record of the request.
    assert "request req-1" in caplog.text
    assert "403, job_not_deployed, request req-2" in caplog.text


def test_a_report_logs_only_the_type_of_an_unexpected_error(caplog):
    failing = Identity(ValueError("https://example.test/?token=secret"))

    assert platform_events._report(EVENT, failing) == "refused"
    assert "ValueError" in caplog.text
    assert "secret" not in caplog.text


@pytest.fixture
def anyio_backend():
    return "asyncio"
