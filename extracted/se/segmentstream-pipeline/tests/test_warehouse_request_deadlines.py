"""The deadline of the engine's own warehouse requests, on the real BigQuery client.

The client is the installed one, connected as the warehouse connects it, with its requests
intercepted at the ``requests`` transport, below its credentials: each request is recorded with
when it was sent and the time its transport gave it, and answered by a stand-in of the BigQuery
API on a virtual clock. The client's own retries and polling, the worker's pauses and each
request run on that clock, so nothing here really waits.

The bound these tests hold the engine to, as the continuation spec states it: no request of a
wait, a lookup, a submission or the work that ends a leg is sent once its deadline has passed,
and none is given time past it, a refresh of credentials before it included.
"""

import json
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import ibis
import pytest
import requests
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery

from segmentstream import WarehouseResource, _deployment_credentials, _google_credentials
from segmentstream._deployment_credentials import (
    GOOGLE_TOKEN,
    DeploymentGoogleCredentials,
    DeploymentIdentity,
    _TokenCache,
)
from segmentstream.warehouse._journal import QUERY, SCRATCH, Journal, _JobEnd
from segmentstream.warehouse._leg import CLEANUP_SECONDS, LegBudget, LegEnded

CATALOG = "ss-dev-workspace"
KEY = "run-1\0gold/revenue\0attempt-1"
NOW = datetime(2026, 11, 12, 12, 0, tzinfo=UTC)
#: What a request hangs for when its transport gives it no timeout at all.
FOREVER = 900.0


class VirtualTime:
    """The process's monotonic clock and sleep, virtual: the client's retries and polling, the
    worker's pauses, a slow refresh and each request move it."""

    def __init__(self) -> None:
        self.now = 10_000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(seconds, 0.0)


@dataclass(frozen=True)
class Sent:
    method: str
    path: str
    query: dict[str, list[str]]
    at: float
    #: The time the transport gave the request to connect and be answered; None for none.
    given: float | None


#: An answer that never comes: the request hangs until its transport gives up.
HANG = object()


class BigQueryApi:
    """The BigQuery API behind the client's transport. ``answer(sent)`` gives each request's
    reply: ``(status, body, seconds it takes)``, or :data:`HANG`."""

    def __init__(self, time_: VirtualTime, answer: Callable[[Sent], Any]) -> None:
        self.time = time_
        self.answer = answer
        self.sent: list[Sent] = []

    def send(self, request: Any, **options: Any) -> requests.Response:
        given = _given(options.get("timeout"))
        url = urlsplit(request.url)
        sent = Sent(request.method, url.path, parse_qs(url.query), self.time(), given)
        self.sent.append(sent)
        reply = self.answer(sent)
        if reply is HANG:
            self.time.sleep(FOREVER if given is None else given)
            raise requests.exceptions.ReadTimeout("read timed out")
        status, body, seconds = reply
        if given is not None and seconds > given:
            # The answer would come after the transport gave up.
            self.time.sleep(given)
            raise requests.exceptions.ReadTimeout("read timed out")
        self.time.sleep(seconds)
        response = requests.Response()
        response.status_code = status
        response._content = json.dumps(body).encode()
        response.headers["Content-Type"] = "application/json; charset=UTF-8"
        response.url = request.url
        response.request = request
        response.encoding = "utf-8"
        response.reason = "OK" if status == 200 else "Service Unavailable"
        return response

    def bounded_by(self, deadline: float) -> None:
        """No request was sent once ``deadline`` had passed, and none was given time past it."""
        for sent in self.sent:
            assert sent.at < deadline, sent
            assert sent.given is not None and sent.at + sent.given <= deadline + 1e-9, sent


def _given(timeout: Any) -> float | None:
    """How long the transport waits for an answer with ``timeout`` (its connection is quick)."""
    from urllib3.util import Timeout

    if isinstance(timeout, Timeout):
        parts = [timeout.total, timeout._read]
        known = [float(part) for part in parts if isinstance(part, int | float)]
        return min(known) if known else None
    if isinstance(timeout, tuple):
        return float(timeout[1]) if timeout[1] is not None else None
    return None if timeout is None else float(timeout)


def unavailable(seconds: float = 0.2) -> tuple[int, dict[str, Any], float]:
    return (
        503,
        {
            "error": {
                "code": 503,
                "message": "Service Unavailable",
                "errors": [{"reason": "backendError", "message": "Service Unavailable"}],
            }
        },
        seconds,
    )


def job_resource(job_id: str, state: str) -> dict[str, Any]:
    return {
        "jobReference": {"projectId": CATALOG, "jobId": job_id, "location": "EU"},
        "configuration": {"query": {"query": "SELECT 1 AS v"}},
        "status": {"state": state},
    }


def query_results(job_id: str, sent: Sent, *, complete: bool) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "bigquery#getQueryResultsResponse",
        "jobReference": {"projectId": CATALOG, "jobId": job_id, "location": "EU"},
        "jobComplete": complete,
    }
    if complete:
        body["schema"] = {"fields": [{"name": "v", "type": "INTEGER", "mode": "NULLABLE"}]}
        body["totalRows"] = "1"
        if sent.query.get("maxResults") != ["0"]:
            body["rows"] = [{"f": [{"v": "1"}]}]
    return body


def connected(
    monkeypatch: pytest.MonkeyPatch, time_: VirtualTime, api: BigQueryApi, credentials: Any = None
) -> WarehouseResource:
    """The warehouse, connected to the real BigQuery client as the engine connects it."""
    monkeypatch.setattr("time.monotonic", time_)
    monkeypatch.setattr("time.sleep", time_.sleep)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", api.send)
    used = credentials or AnonymousCredentials()
    monkeypatch.setattr(_google_credentials, "managed_google_credentials", lambda: used)

    def connect(**options: Any) -> Any:
        client = bigquery.Client(
            project=options["project_id"],
            credentials=options["credentials"],
            location=options["location"],
        )
        return SimpleNamespace(client=client)

    monkeypatch.setattr(ibis.bigquery, "connect", connect)
    return WarehouseResource(
        engine="bigquery", catalog=CATALOG, default_namespace="gold", location="EU"
    )


def running(client: Any, job_id: str) -> Any:
    return bigquery.QueryJob.from_api_repr(job_resource(job_id, "RUNNING"), client)


# Finding: a wait's requests each got the client's retry, and a result poll two minutes.


def test_a_wait_through_503s_on_its_status_and_its_result_polls_ends_by_the_budget(monkeypatch):
    """BigQuery answers the job's status (``jobs.get``) with 503s for the first 300 seconds,
    and from then on its result polls (``getQueryResults``), while the job runs on. Each of the
    client's requests used to get the client's own retry afresh, so the second outage began a
    new ten-minute allowance: the leg ended long after its 600-second budget. Now no request of
    the wait is sent once the budget is spent or given time past it, and the leg ends by the
    budget's end."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        elapsed = time_() - began
        if sent.method == "GET" and sent.path.endswith(f"/jobs/{job_id}"):
            return unavailable() if elapsed < 300 else (200, job_resource(job_id, "RUNNING"), 0.1)
        if sent.method == "GET" and sent.path.endswith(f"/queries/{job_id}"):
            return unavailable()
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 600.0
    journal = Journal(KEY, None, LegBudget(deadline, time_, limit=began + 800.0, sleep=time_.sleep))

    with pytest.raises(LegEnded):
        journal._settled(client, (job_id, "EU"), running(client, job_id), _JobEnd(None))

    assert journal.leg_ended
    assert time_() <= deadline + 1e-9, f"the leg ended after {time_() - began:.1f} s"
    api.bounded_by(deadline)
    paths = {sent.path.rsplit("/", 2)[-2] for sent in api.sent}
    assert paths == {"jobs", "queries"}, "both kinds of request were made"
    assert any(sent.at - began > 590 for sent in api.sent), "it kept asking while time was left"


def test_a_wait_through_503s_still_returns_the_rows_of_a_job_that_finishes(monkeypatch):
    """The same outage, and the job finishes at second 520: the wait returns its rows, read as
    the client reads them."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        elapsed = time_() - began
        done = elapsed >= 520
        if sent.method == "GET" and sent.path.endswith(f"/jobs/{job_id}"):
            if elapsed < 200:
                return unavailable()
            return 200, job_resource(job_id, "DONE" if done else "RUNNING"), 0.1
        if sent.method == "GET" and sent.path.endswith(f"/queries/{job_id}"):
            if 200 <= elapsed < 500:
                return unavailable()
            return 200, query_results(job_id, sent, complete=done), 0.1 if done else 10.0
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 600.0
    journal = Journal(KEY, None, LegBudget(deadline, time_, limit=began + 800.0, sleep=time_.sleep))

    job, rows = journal._settled(client, (job_id, "EU"), running(client, job_id), _JobEnd(None))

    assert job.state == "DONE" and not journal.leg_ended
    api.bounded_by(deadline)
    waited = len(api.sent)
    assert rows.total_rows == 1 and [row["v"] for row in rows] == [1]
    # The rows are read after the wait, as the client always read them: with its own timeout
    # (it raises a result read's to two minutes), not the wait's deadline.
    (read,) = api.sent[waited:]
    assert read.path.endswith(f"/queries/{job_id}") and read.given == 120.0


def test_a_result_poll_that_hangs_ends_the_wait_by_the_budget(monkeypatch):
    """Ten seconds are left, the job runs, and its result poll gets no answer. The client gives
    a result poll's transport at least two minutes: the wait used to take 120 seconds. Now the
    poll is given what is left of the budget, and the leg ends by its end."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        if sent.path.endswith(f"/jobs/{job_id}"):
            return 200, job_resource(job_id, "RUNNING"), 0.1
        if sent.path.endswith(f"/queries/{job_id}"):
            return HANG
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 10.0
    journal = Journal(KEY, None, LegBudget(deadline, time_, limit=began + 210.0, sleep=time_.sleep))

    with pytest.raises(LegEnded):
        journal._settled(client, (job_id, "EU"), running(client, job_id), _JobEnd(None))

    assert time_() <= deadline + 1e-9, f"the wait took {time_() - began:.1f} s"
    api.bounded_by(deadline)
    assert any(sent.path.endswith(f"/queries/{job_id}") for sent in api.sent)


# Finding: a journaled query's submission was sent with no transport timeout.


def _query(journal: Journal, client: Any) -> Any:
    return journal.call_job(
        client,
        QUERY,
        "SELECT 1 AS v",
        statement=lambda: "SELECT 1 AS v",
        # As the warehouse resolves it: once per attempt, kept in the journal.
        location=lambda: journal.location(lambda: "EU"),
        complete=lambda job, rows: (None, [row["v"] for row in rows]),
        answer=lambda value, job: value,
    )


def test_a_submission_that_hangs_ends_the_leg_by_the_budget_and_is_submitted_once(monkeypatch):
    """The submission's request gets no answer. It used to go with no transport timeout at all,
    and returned after 900 seconds of a 600-second budget. Now it is given what is left of the
    budget, its answer is taken as lost, the leg ends by the budget's end with the call
    running, and the next leg finds the job under its id rather than submitting another."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)
    arrived = {"job": False}

    def answer(sent: Sent) -> Any:
        if sent.method == "POST" and sent.path.endswith("/jobs"):
            # The job reaches BigQuery; its answer never comes back.
            arrived["job"] = True
            return HANG
        if sent.path.endswith(f"/jobs/{job_id}"):
            assert arrived["job"]
            return 200, job_resource(job_id, "DONE"), 0.1
        if sent.path.endswith(f"/queries/{job_id}"):
            return 200, query_results(job_id, sent, complete=True), 0.1
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 600.0
    budget = LegBudget(deadline, time_, limit=began + 800.0, sleep=time_.sleep)
    first = Journal(KEY, None, budget)

    with pytest.raises(LegEnded):
        _query(first, client)

    assert time_() <= deadline + 1e-9, f"the submission took {time_() - began:.1f} s"
    api.bounded_by(deadline)

    later = time_()
    second = Journal(KEY, first.state, LegBudget(later + 600.0, time_, limit=later + 800.0))
    assert _query(second, client) == [1]
    assert [sent.method for sent in api.sent].count("POST") == 1, "submitted once"


def test_a_submission_made_once_the_budget_is_spent_still_goes(monkeypatch):
    """A step's function may run past the budget and then make a call. Its submission still
    goes, as it always has, with a deadline of its own: 30 seconds from when it is sent. The
    wait on its job then ends the leg, and the next leg waits on it."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        if sent.method == "POST" and sent.path.endswith("/jobs"):
            return 200, job_resource(job_id, "RUNNING"), 0.5
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    spent = LegBudget(began - 5.0, time_, limit=began + 195.0, sleep=time_.sleep)
    journal = Journal(KEY, None, spent)

    with pytest.raises(LegEnded):
        _query(journal, client)

    assert [sent.method for sent in api.sent] == ["POST"]
    api.bounded_by(began + 30.0)
    assert journal.running is not None and journal.running.job_id == job_id


def test_a_first_query_made_late_in_the_invocation_is_sent_and_the_next_leg_finds_it(monkeypatch):
    """The step's first call comes 701 seconds into an invocation with a 600-second budget and
    an 800-second limit (slow preparation: an in-memory upload, say), and BigQuery is to choose
    where its job runs. The submission was held back once more than halfway to the limit, and
    with no location to look the job up in, the call raised ``JobEndUnknown`` and the attempt
    failed. It is sent, as it always was: the journal learns where the job runs, the wait ends
    the leg, and the next leg finds the job there."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        if sent.method == "POST" and sent.path.endswith("/jobs"):
            return 200, job_resource(job_id, "RUNNING"), 0.5
        if sent.path.endswith(f"/jobs/{job_id}"):
            assert sent.query.get("location") == ["EU"], "looked up where BigQuery ran it"
            return 200, job_resource(job_id, "DONE"), 0.1
        if sent.path.endswith(f"/queries/{job_id}"):
            return 200, query_results(job_id, sent, complete=True), 0.1
        raise AssertionError(sent)

    def query(journal: Journal) -> Any:
        return journal.call_job(
            client,
            QUERY,
            "SELECT 1 AS v",
            statement=lambda: "SELECT 1 AS v",
            # Nothing resolved a location: BigQuery chooses, and the journal keeps its choice.
            location=lambda: journal.location(lambda: None),
            complete=lambda job, rows: (None, [row["v"] for row in rows]),
            answer=lambda value, job: value,
        )

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    budget = LegBudget(began + 600.0, time_, limit=began + 800.0, sleep=time_.sleep)
    first = Journal(KEY, None, budget)
    time_.sleep(701.0)

    with pytest.raises(LegEnded):
        query(first)

    assert [sent.method for sent in api.sent] == ["POST"], "sent once, and nothing after it"
    assert api.sent[0].given is not None and api.sent[0].given <= 30.0
    assert first.running is not None and first.running.job_id == job_id

    later = time_()
    second = Journal(KEY, first.state, LegBudget(later + 600.0, time_, limit=later + 800.0))
    assert query(second) == [1]
    assert [sent.method for sent in api.sent].count("POST") == 1, "submitted once"


def test_one_failed_read_of_a_finished_jobs_result_does_not_fail_the_call(monkeypatch):
    """The job is done, and the first request for its result gets one 503; the next would
    succeed. In a leg the wait polls without the client's own retry, so that 503 reached the
    call, which recorded itself failed with nearly all of its budget left, and every later leg
    replayed the failure. The failure is the read's: the result is read again, and the call
    returns its rows."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)
    refused = {"reads": 0}

    def answer(sent: Sent) -> Any:
        if sent.method == "POST" and sent.path.endswith("/jobs"):
            return 200, job_resource(job_id, "DONE"), 0.5
        if sent.path.endswith(f"/jobs/{job_id}"):
            return 200, job_resource(job_id, "DONE"), 0.1
        if sent.path.endswith(f"/queries/{job_id}"):
            if not refused["reads"]:
                refused["reads"] += 1
                return unavailable()
            return 200, query_results(job_id, sent, complete=True), 0.1
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 600.0
    journal = Journal(KEY, None, LegBudget(deadline, time_, limit=began + 800.0, sleep=time_.sleep))

    assert _query(journal, client) == [1]

    assert refused["reads"] == 1, "the read was refused once"
    assert time_() - began < 10.0, "and read again at once, not at the budget's end"
    assert journal.failure is None and journal.running is None
    assert [sent.method for sent in api.sent].count("POST") == 1


def test_a_finished_jobs_result_that_cannot_be_read_ends_the_leg_and_is_read_in_the_next(
    monkeypatch,
):
    """The job is done and every request for its result gets a 503 for the rest of the leg.
    The call is not recorded failed: the leg ends by its budget with the call running, and the
    next leg reads the result of the same job."""
    time_ = VirtualTime()
    began = time_()
    job_id = Journal(KEY).job_id(0)

    def answer(sent: Sent) -> Any:
        if sent.method == "POST" and sent.path.endswith("/jobs"):
            return 200, job_resource(job_id, "DONE"), 0.5
        if sent.path.endswith(f"/jobs/{job_id}"):
            return 200, job_resource(job_id, "DONE"), 0.1
        if sent.path.endswith(f"/queries/{job_id}"):
            if time_() - began < 600.0:
                return unavailable()
            return 200, query_results(job_id, sent, complete=True), 0.1
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    client = connected(monkeypatch, time_, api).backend.client
    deadline = began + 600.0
    first = Journal(KEY, None, LegBudget(deadline, time_, limit=began + 800.0, sleep=time_.sleep))

    with pytest.raises(LegEnded):
        _query(first, client)

    assert time_() <= deadline + 1e-9, f"the leg ended after {time_() - began:.1f} s"
    api.bounded_by(deadline)
    assert first.running is not None and first.running.job_id == job_id

    later = time_()
    second = Journal(KEY, first.state, LegBudget(later + 600.0, time_, limit=later + 800.0))
    assert _query(second, client) == [1]
    assert [sent.method for sent in api.sent].count("POST") == 1, "submitted once"


# Finding: a refresh of credentials and the request after it spent one allowance twice.


def _slow_credentials(monkeypatch: pytest.MonkeyPatch, time_: VirtualTime) -> tuple[Any, list]:
    """The deployment's own credentials, whose token request SegmentStream answers after 29
    seconds; and the transport timeouts the token requests were given."""
    given: list[float] = []

    def issued(request: object, timeout: float, *_: object) -> bytes:
        given.append(timeout)
        if timeout < 29.0:
            time_.sleep(timeout)
            raise TimeoutError("timed out")
        time_.sleep(29.0)
        expires = (NOW + timedelta(hours=1)).isoformat().replace("+00:00", "Z")
        return json.dumps({"accessToken": "ya29.slow", "expiresAt": expires}).encode()

    monkeypatch.setattr(_deployment_credentials, "_open", issued)
    identity = DeploymentIdentity(
        "https://segmentstream.example",
        "b12c66ab-e5fe-4f13-886e-9029bf89ea48",
        "org_acme",
        lambda: "oidc-token",
    )
    return DeploymentGoogleCredentials(
        identity, now=lambda: NOW, cache=_TokenCache(GOOGLE_TOKEN, time_)
    ), given


def test_a_drop_after_a_slow_refresh_keeps_to_the_cleanups_deadline(monkeypatch, caplog):
    """A finished step's drop, with a 30-second deadline: the credentials' refresh before it
    takes 29 seconds, and the drop then hangs. The drop used to keep the timeout it was given
    before the refresh, and returned after 59 seconds. Now it is given what the refresh left,
    and the cleanup ends by its deadline; the table is left to its expiry."""
    time_ = VirtualTime()

    def answer(sent: Sent) -> Any:
        if sent.method == "DELETE":
            return HANG
        raise AssertionError(sent)

    api = BigQueryApi(time_, answer)
    credentials, token_timeouts = _slow_credentials(monkeypatch, time_)
    warehouse = connected(monkeypatch, time_, api, credentials)
    began = time_()
    budget = LegBudget(began + 100.0, time_, limit=began + 300.0, sleep=time_.sleep)
    journal = Journal(KEY, None, budget)
    journal._begin(0, SCRATCH, "scratch", ["gold", "_segmentstream_scratch_c0"])

    warehouse.finish_journal(journal)

    deadline = began + CLEANUP_SECONDS
    assert time_() <= deadline + 1e-9, f"the cleanup took {time_() - began:.1f} s"
    assert token_timeouts == [CLEANUP_SECONDS], "the token request kept to the deadline"
    assert [sent.method for sent in api.sent] == ["DELETE"]
    api.bounded_by(deadline)
    assert api.sent[0].at == pytest.approx(began + 29.0), "sent once the refresh was done"
    assert "expires on its own" in caplog.text


def test_a_request_with_no_time_left_after_a_refresh_is_not_sent(monkeypatch):
    """The refresh takes all the time a lookup had: the lookup is not sent at all, and fails as
    a timed-out request does (which the client's own retry does not try again), so the call
    reconciles it as one."""
    time_ = VirtualTime()
    api = BigQueryApi(time_, lambda sent: (200, job_resource("j", "DONE"), 0.1))
    credentials, _ = _slow_credentials(monkeypatch, time_)
    client = connected(monkeypatch, time_, api, credentials).backend.client
    began = time_()
    budget = LegBudget(began + 29.0, time_, limit=began + 229.0, sleep=time_.sleep)

    with pytest.raises(TimeoutError):
        Journal._get_job(client, "j", "EU", budget.work())

    assert api.sent == []
    assert time_() == pytest.approx(began + 29.0)


def test_requests_outside_the_engines_deadlines_go_as_the_client_sends_them(monkeypatch):
    """The bound holds only the engine's own requests: an ordinary request of a leg's work,
    with the leg's budget spent, goes with the timeout the client gives it."""
    from segmentstream import _deadline

    time_ = VirtualTime()
    api = BigQueryApi(time_, lambda sent: (200, job_resource("j", "DONE"), 0.1))
    client = connected(monkeypatch, time_, api).backend.client
    spent = LegBudget(time_() - 5.0, time_, limit=time_() + 195.0, sleep=time_.sleep)

    with _deadline.within(spent.work()):
        client.get_job("j", location="EU", timeout=77.0)

    assert [sent.given for sent in api.sent] == [77.0]


def test_the_bound_wraps_the_clients_transport_once(monkeypatch):
    from segmentstream.warehouse._leg import bound_requests

    time_ = VirtualTime()
    api = BigQueryApi(time_, lambda sent: (200, {}, 0.0))
    client = connected(monkeypatch, time_, api).backend.client
    adapters = dict(client._http.adapters)
    bound_requests(client)
    assert dict(client._http.adapters) == adapters
    assert bound_requests(SimpleNamespace()) is not None, "a stand-in is left as it is"


def test_a_cancel_after_a_slow_refresh_keeps_to_its_deadline(monkeypatch):
    """The cancel of a job a failed attempt left running, built as the drops are: a slow
    refresh before its request leaves the request only what is left of the cancel's 30
    seconds."""
    from segmentstream.warehouse._resource import CANCEL_WAIT_SECONDS

    time_ = VirtualTime()

    def answer(sent: Sent) -> Any:
        return HANG

    api = BigQueryApi(time_, answer)
    credentials, _ = _slow_credentials(monkeypatch, time_)
    warehouse = connected(monkeypatch, time_, api, credentials)
    journal = Journal(KEY)
    journal._begin(0, QUERY, "query", None)
    journal._location = "EU"
    began = time_()
    budget = LegBudget(began + 100.0, time_, limit=began + 300.0, sleep=time_.sleep)

    assert not warehouse.cancel_journaled_job(Journal(KEY, journal.state, budget))

    deadline = began + CANCEL_WAIT_SECONDS
    assert time_() <= deadline + 1e-9, f"the cancel took {time_() - began:.1f} s"
    assert api.sent and api.sent[0].method == "POST"
    api.bounded_by(deadline)


def test_the_bound_is_threadsafe_per_context(monkeypatch):
    """The deadline that governs a request is the one stated in the sending thread's context:
    another thread's requests go as the client sends them."""
    from segmentstream import _deadline

    time_ = VirtualTime()
    api = BigQueryApi(time_, lambda sent: (200, job_resource("j", "DONE"), 0.0))
    client = connected(monkeypatch, time_, api).backend.client
    other: list[Any] = []

    with _deadline.sending_within(_deadline.Deadline(time_() + 5.0, time_, time_.sleep)):
        thread = threading.Thread(
            target=lambda: other.append(client.get_job("j", location="EU", timeout=77.0))
        )
        thread.start()
        thread.join()
        client.get_job("j", location="EU", timeout=77.0)

    assert [sent.given for sent in api.sent] == [77.0, 5.0]
