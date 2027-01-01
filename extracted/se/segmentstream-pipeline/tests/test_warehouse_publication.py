"""Publication jobs against a stand-in BigQuery client whose jobs outlive their submitter."""

import json
import re
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from datetime import date
from types import SimpleNamespace
from typing import Any

import ibis
import pytest
import requests
from google.api_core.exceptions import (
    BadRequest,
    Conflict,
    Forbidden,
    NotFound,
    ServiceUnavailable,
)
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery

from segmentstream import RelationAddress, WarehouseMaterializationError, WarehouseResource
from segmentstream.warehouse import _publication, _resource


class Job:
    """A job that runs on its own: done at once, or when :meth:`finish` is called."""

    def __init__(self, job_id: str, apply: Any, *, held: bool = False) -> None:
        self.job_id = job_id
        self.state = "RUNNING"
        self._apply = apply
        self._done = threading.Event()
        if not held:
            self.finish()

    def finish(self) -> None:
        self._apply()
        self.state = "DONE"
        self._done.set()

    def result(self, timeout: float | None = None) -> list[object]:
        self._done.wait()
        return []


class Client:
    """Jobs by location and id, as BigQuery keeps them: an id is taken once per location.

    A job submitted without a location runs where the tables it names live (the dataset's
    location), or in the US when it names none; a lookup without one looks in the US.
    """

    def __init__(self, dataset_location: str = "EU") -> None:
        self.dataset_location = dataset_location
        self.jobs: dict[tuple[str, str], Job] = {}
        self.target: str | None = None
        self.submitted: list[tuple[str, str]] = []
        self.hold: set[str] = set()
        self.datasets_read: list[str] = []

    def get_dataset(self, name: str) -> SimpleNamespace:
        self.datasets_read.append(name)
        return SimpleNamespace(location=self.dataset_location)

    def get_job(self, job_id: str, location: str | None = None) -> Job:
        key = (location or "US", job_id)
        if key not in self.jobs:
            raise NotFound(job_id)
        return self.jobs[key]

    def query(self, sql: str, *, location: str | None = None, job_id: str, **_: object) -> Job:
        names_tables = sql != _publication._PLACEHOLDER_QUERY
        key = (location or (self.dataset_location if names_tables else "US"), job_id)
        if key in self.jobs:
            raise Conflict(job_id)
        self.submitted.append(key)

        def apply() -> None:
            if sql.startswith("CREATE OR REPLACE TABLE"):
                self.target = sql.rsplit("AS ", 1)[1]

        job = Job(job_id, apply, held=names_tables and job_id in self.hold)
        self.jobs[key] = job
        return job


class FaultyClient(Client):
    """BigQuery whose next commit submission meets ``fault``.

    ``refused``: BigQuery answers the submission with a refusal, so no job exists. ``failed``:
    it accepts the job, which then fails. ``unanswered``: the connection drops before an answer
    comes, so the job may or may not exist. ``polling``: it accepts the job, which runs on,
    while waiting for it fails; :meth:`finish` ends it later. ``unreadable``: it refuses the
    submission, and looking the job up fails too.
    """

    def __init__(self, fault: str | None = None) -> None:
        super().__init__()
        self.fault = fault
        self.accepted: Job | None = None
        self.unreadable = False

    def get_job(self, job_id: str, location: str | None = None) -> Job:
        if self.unreadable:
            raise ServiceUnavailable("Service unavailable.")
        return super().get_job(job_id, location=location)

    def query(self, sql: str, *, location: str | None = None, job_id: str, **_: object) -> Job:
        fault, self.fault = self.fault, None
        self.unreadable = fault == "unreadable"
        if fault in ("refused", "unreadable"):
            raise Forbidden(
                "Access Denied: Table ss-dev-workspace:gold.revenue",
                errors=[{"reason": "accessDenied", "message": "Access Denied", "domain": "global"}],
            )
        if fault == "unanswered":
            raise requests.exceptions.ConnectionError("Connection aborted.")
        if fault == "polling":
            self.hold.add(job_id)
        job = super().query(sql, location=location, job_id=job_id)
        if fault == "failed":
            job.result = _raises(BadRequest("Syntax error: Unexpected end of script"))  # type: ignore[method-assign]
        if fault == "polling":
            job.result = _raises(requests.exceptions.ConnectionError("Connection aborted."))  # type: ignore[method-assign]
            self.accepted = job
        return job

    def finish(self) -> None:
        """The accepted job, still running when its wait failed, ends."""
        assert self.accepted is not None
        self.accepted.finish()


def _raises(error: BaseException) -> Any:
    def result(timeout: float | None = None) -> list[object]:
        raise error

    return result


class RetriedInsert:
    """BigQuery's REST API behind the real client, for the review of #1128's sequence.

    BigQuery accepts the first insert of a job and the response is lost (the connection drops);
    the client's own RPC retry inserts the same id again and is refused with ``403
    apiLimitExceeded``. The job runs on until :meth:`finish`. Jobs and query results are served
    as BigQuery serves them, so the real client looks the job up and polls it.
    """

    is_mtls = False
    PROJECT = "ss-dev-workspace"

    def __init__(self) -> None:
        self.inserts: list[str] = []
        self.query: str | None = None
        self.polls = 0
        self._done = threading.Event()

    def finish(self) -> None:
        self._done.set()

    def client(self) -> bigquery.Client:
        return bigquery.Client(
            project=self.PROJECT, credentials=AnonymousCredentials(), location="EU", _http=self
        )

    def request(self, method: str, url: str, data: Any = None, **_: object) -> requests.Response:
        path = url.split("?")[0]
        if method == "POST" and path.endswith("/jobs"):
            body = json.loads(data)
            self.inserts.append(body["jobReference"]["jobId"])
            if len(self.inserts) == 1:
                self.query = body["configuration"]["query"]["query"]
                raise requests.exceptions.ConnectionError("Connection aborted.")
            message = "API limit exceeded: Quota exceeded for quota metric 'Read requests'"
            return self._reply(
                method,
                url,
                403,
                {
                    "error": {
                        "code": 403,
                        "message": message,
                        "errors": [
                            {"reason": "apiLimitExceeded", "message": message, "domain": "global"}
                        ],
                    }
                },
            )
        found = re.search(r"/(jobs|queries)/([^/]+)$", path)
        assert method == "GET" and found, f"unexpected {method} {url}"
        kind, job_id = found.groups()
        if self.query is None or job_id != self.inserts[0]:
            return self._reply(method, url, 404, {"error": {"code": 404, "message": "Not found"}})
        self.polls += 1
        reference = {"projectId": self.PROJECT, "jobId": job_id, "location": "EU"}
        done = self._done.is_set()
        if kind == "queries":
            return self._reply(
                method,
                url,
                200,
                {
                    "jobReference": reference,
                    "jobComplete": done,
                    "totalRows": "0",
                    "schema": {"fields": []},
                },
            )
        return self._reply(
            method,
            url,
            200,
            {
                "jobReference": reference,
                "configuration": {"query": {"query": self.query, "useLegacySql": False}},
                "status": {"state": "DONE" if done else "RUNNING"},
            },
        )

    @staticmethod
    def _reply(method: str, url: str, status: int, body: object) -> requests.Response:
        reply = requests.Response()
        reply.status_code = status
        reply.request = requests.Request(method, url).prepare()
        reply.headers["Content-Type"] = "application/json"
        reply._content = json.dumps(body).encode()
        return reply


class Backend:
    def __init__(self, client: Client, output: str) -> None:
        self.client = client
        self.output = output

    def create_database(self, name: str, **_: object) -> None:
        return None

    def compile(self, expression: object) -> str:
        return self.output

    def table(self, name: str, *, database: object) -> ibis.expr.types.Table:
        return ibis.table({"v": "string"}, name=name)


class Jobs:
    """A publication's jobs as the engine keeps them: registered, with their location, first."""

    def __init__(self, prior: tuple[tuple[str, str], ...], prefix: str) -> None:
        self._prior = prior
        self._prefix = prefix
        self.registered: list[tuple[str, str]] = []
        self.ends: list[str] = []

    def prior(self) -> tuple[tuple[str, str], ...]:
        return self._prior

    def next_id(self, location: str) -> str:
        job_id = f"{self._prefix}_m{len(self.registered)}"
        self.registered.append((job_id, location))
        return job_id

    def ended(self, job_id: str) -> None:
        self.ends.append(job_id)

    @property
    def unknown(self) -> list[str]:
        """The ids given whose job's end the warehouse has not reported."""
        return [job_id for job_id, _ in self.registered if job_id not in self.ends]


def fenced(jobs: Jobs) -> Any:
    """The publication the engine's fence hands the warehouse: these jobs, held throughout."""
    return lambda: nullcontext(jobs)


ADDRESS = RelationAddress(catalog="ss-dev-workspace", namespace="gold", name="revenue")


def warehouse(
    monkeypatch: pytest.MonkeyPatch, backend: Backend, location: str | None = "EU"
) -> WarehouseResource:
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
    return WarehouseResource(
        engine="bigquery", catalog="ss-dev-workspace", default_namespace="gold", location=location
    )


def expression() -> ibis.expr.types.Table:
    return ibis.table({"v": "string"}, name="source")


def test_a_commit_waits_for_an_older_attempts_surviving_job(monkeypatch):
    """Attempt 1's job outlived its worker; attempt 2's commit lands only after it, so last."""
    client = Client()
    client.hold.add("attempt1_m0")
    client.query("CREATE OR REPLACE TABLE x AS attempt 1", location="EU", job_id="attempt1_m0")
    jobs = Jobs((("attempt1_m0", "EU"),), "attempt2")
    second = warehouse(monkeypatch, Backend(client, "attempt 2"))
    done = threading.Event()

    def publish() -> None:
        second.replace_table(address=ADDRESS, expression=expression(), publishing=fenced(jobs))
        done.set()

    worker = threading.Thread(target=publish)
    worker.start()
    time.sleep(0.2)
    assert not done.is_set() and client.submitted == [("EU", "attempt1_m0")], "it waits"
    client.jobs[("EU", "attempt1_m0")].finish()
    worker.join(5)
    assert done.is_set() and client.submitted == [("EU", "attempt1_m0"), ("EU", "attempt2_m0")]
    assert client.target == "attempt 2", "the newest attempt's output is the last written"
    assert jobs.registered == [("attempt2_m0", "EU")]


def test_a_repeated_submission_under_one_id_runs_once(monkeypatch):
    """BigQuery knows the id already: the job was submitted, so the warehouse waits on it."""
    client = Client()
    first = warehouse(monkeypatch, Backend(client, "attempt 1"))
    first.replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(Jobs((), "attempt1"))
    )
    again = warehouse(monkeypatch, Backend(client, "attempt 1 again"))
    again.replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(Jobs((), "attempt1"))
    )
    assert client.submitted == [("EU", "attempt1_m0")] and client.target == "attempt 1"


def test_an_id_recorded_but_never_submitted_can_never_run_later(monkeypatch):
    """A newer attempt fills an older recorded id with a no-op job; the old one is refused."""
    client = Client()
    newer = warehouse(monkeypatch, Backend(client, "attempt 2"))
    newer.replace_table(
        address=ADDRESS,
        expression=expression(),
        publishing=fenced(Jobs((("attempt1_m0", "EU"),), "attempt2")),
    )
    assert client.submitted == [("EU", "attempt1_m0"), ("EU", "attempt2_m0")]
    assert client.target == "attempt 2"
    # The older worker, still alive, submits under its recorded id: it finds the no-op job.
    late = warehouse(monkeypatch, Backend(client, "attempt 1"))
    late.replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(Jobs((), "attempt1"))
    )
    assert client.target == "attempt 2"
    assert client.submitted == [("EU", "attempt1_m0"), ("EU", "attempt2_m0")]


def test_a_failed_older_job_is_as_done_as_a_successful_one():
    client = Client()
    failed = Job("old", lambda: None)

    def fail(timeout: float | None = None) -> list[object]:
        raise RuntimeError("the old job failed")

    failed.result = fail  # type: ignore[method-assign]
    client.jobs[("EU", "old")] = failed
    _publication.settle(client, "old", "EU")  # done, if failed: nothing to wait for
    stuck = Job("stuck", lambda: None, held=True)
    stuck.result = fail  # type: ignore[method-assign]
    client.jobs[("EU", "stuck")] = stuck
    with pytest.raises(RuntimeError):
        _publication.settle(client, "stuck", "EU")  # a lost wait is no ending


def test_without_a_configured_location_every_job_runs_in_the_datasets_location(monkeypatch):
    """Round 5, finding 2: an older job is looked up where it runs, never claimed elsewhere.

    The warehouse has no configured location and the dataset lives outside the US. Attempt 1
    registered its job with the dataset's location and the job still runs. Attempt 2 finds it
    there and waits; a lookup without a location would look in the US, find nothing, and fill
    the id with a no-op job there, which would not stop the real one.
    """
    client = Client(dataset_location="asia-northeast1")
    client.hold.add("attempt1_m0")
    client.query(
        "CREATE OR REPLACE TABLE x AS attempt 1", location="asia-northeast1", job_id="attempt1_m0"
    )
    jobs = Jobs((("attempt1_m0", "asia-northeast1"),), "attempt2")
    second = warehouse(monkeypatch, Backend(client, "attempt 2"), location=None)
    done = threading.Event()

    def publish() -> None:
        second.replace_table(address=ADDRESS, expression=expression(), publishing=fenced(jobs))
        done.set()

    worker = threading.Thread(target=publish)
    worker.start()
    time.sleep(0.2)
    assert not done.is_set(), "it waits for the older job in that job's own location"
    assert ("US", "attempt1_m0") not in client.jobs, "no placeholder in another region"
    client.jobs[("asia-northeast1", "attempt1_m0")].finish()
    worker.join(5)
    assert done.is_set() and client.target == "attempt 2"
    assert jobs.registered == [("attempt2_m0", "asia-northeast1")], "registered where it runs"
    assert client.submitted[-1] == ("asia-northeast1", "attempt2_m0")
    assert client.datasets_read == ["ss-dev-workspace.gold"]


def test_an_unused_older_id_is_filled_in_its_recorded_location(monkeypatch):
    """The placeholder lands where the older worker's late submission would, so it is refused."""
    client = Client(dataset_location="asia-northeast1")
    newer = warehouse(monkeypatch, Backend(client, "attempt 2"), location=None)
    newer.replace_table(
        address=ADDRESS,
        expression=expression(),
        publishing=fenced(Jobs((("attempt1_m0", "asia-northeast1"),), "attempt2")),
    )
    assert client.submitted == [
        ("asia-northeast1", "attempt1_m0"),
        ("asia-northeast1", "attempt2_m0"),
    ]
    late = warehouse(monkeypatch, Backend(client, "attempt 1"), location=None)
    late.replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(Jobs((), "attempt1"))
    )
    assert client.target == "attempt 2", "the late job met the placeholder and never ran"
    assert len(client.submitted) == 2


@pytest.mark.parametrize("recorded", ["", None])
def test_an_older_job_without_a_location_fails_the_publication(monkeypatch, recorded):
    """Round 6: a job registered without a location is refused, never looked for in the US.

    Attempt 1's job runs in the dataset's region, but its row names no location. A lookup
    without one would look in the US, find nothing, and fill the id there with a no-op job
    that does not stop the real one; settlement refuses instead, before claiming anything.
    """
    client = Client(dataset_location="asia-northeast1")
    client.hold.add("attempt1_m0")
    client.query(
        "CREATE OR REPLACE TABLE x AS attempt 1", location="asia-northeast1", job_id="attempt1_m0"
    )
    jobs = Jobs((("attempt1_m0", recorded),), "attempt2")  # type: ignore[arg-type]
    newer = warehouse(monkeypatch, Backend(client, "attempt 2"), location=None)
    with pytest.raises(WarehouseMaterializationError, match="registered without a location"):
        newer.replace_table(address=ADDRESS, expression=expression(), publishing=fenced(jobs))
    assert ("US", "attempt1_m0") not in client.jobs, "nothing claimed in the US"
    assert client.submitted == [("asia-northeast1", "attempt1_m0")] and jobs.registered == []


#: Whether the warehouse reports the commit job ended, by how its submission or wait went.
COMMIT_FAULTS = {
    "refused": True,
    "failed": True,
    "unanswered": False,
    "polling": False,
    "unreadable": False,
}


@pytest.mark.parametrize(("fault", "known"), COMMIT_FAULTS.items(), ids=COMMIT_FAULTS.keys())
def test_a_commit_job_is_reported_ended_only_once_its_end_is_known(monkeypatch, fault, known):
    """A refused submission or a finished job ends the commit; an unanswered submission or a
    failed wait leaves BigQuery's job possibly running, so its end stays unknown."""
    client = FaultyClient(fault)
    jobs = Jobs((), "attempt1")
    publisher = warehouse(monkeypatch, Backend(client, "attempt 1"))
    with pytest.raises(WarehouseMaterializationError):
        publisher.replace_table(address=ADDRESS, expression=expression(), publishing=fenced(jobs))
    assert jobs.registered == [("attempt1_m0", "EU")]
    assert jobs.unknown == ([] if known else ["attempt1_m0"])


def test_a_refusal_answering_a_retried_insert_is_waited_on_not_taken_as_the_end(monkeypatch):
    """Review of #1128, round 2: the real client's RPC retry inserts the same id twice.

    BigQuery accepted the first insert, whose response was lost; the retry is refused with a
    403. Looking the job up finds it running, so the commit waits on it, and its end is known
    only once it finished.
    """
    bigquery_api = RetriedInsert()
    jobs = Jobs((), "attempt1")
    publisher = warehouse(monkeypatch, Backend(bigquery_api.client(), "attempt 1"))
    done = threading.Event()

    def publish() -> None:
        publisher.replace_table(address=ADDRESS, expression=expression(), publishing=fenced(jobs))
        done.set()

    worker = threading.Thread(target=publish)
    worker.start()
    deadline = time.monotonic() + 10
    while bigquery_api.polls < 2 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert bigquery_api.inserts == ["attempt1_m0", "attempt1_m0"], "the client retried the insert"
    assert not done.is_set() and jobs.unknown == ["attempt1_m0"], "it waits on the running job"
    bigquery_api.finish()
    worker.join(10)
    assert done.is_set() and jobs.ends == ["attempt1_m0"]


def test_a_commit_that_succeeded_has_no_job_of_unknown_end(monkeypatch):
    client = Client()
    jobs = Jobs((), "attempt1")
    warehouse(monkeypatch, Backend(client, "attempt 1")).replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(jobs)
    )
    assert jobs.ends == ["attempt1_m0"] and jobs.unknown == []


def test_a_configured_location_needs_no_dataset_lookup(monkeypatch):
    client = Client(dataset_location="asia-northeast1")
    jobs = Jobs((), "attempt1")
    warehouse(monkeypatch, Backend(client, "attempt 1"), location="EU").replace_table(
        address=ADDRESS, expression=expression(), publishing=fenced(jobs)
    )
    assert jobs.registered == [("attempt1_m0", "EU")] and client.datasets_read == []


def test_without_jobs_the_model_publishes_through_ibis_as_before(monkeypatch):
    created: list[dict[str, object]] = []
    backend = SimpleNamespace(
        client=Client(),
        create_database=lambda name, **_: None,
        create_table=lambda name, **values: created.append(values) or expression(),
    )
    monkeypatch.setattr(_resource, "_connect_bigquery", lambda configuration: backend)
    resource = WarehouseResource(
        engine="bigquery", catalog="ss-dev-workspace", default_namespace="gold", location="EU"
    )
    resource.replace_table(address=ADDRESS, expression=expression())
    assert len(created) == 1 and backend.client.submitted == []


# ---- partition publications: computed first, committed inside the publication ---------------


def partitioned() -> SimpleNamespace:
    """A target's metadata as BigQuery reports it: native daily partitions on ``day``."""
    return SimpleNamespace(
        time_partitioning=SimpleNamespace(field="day", type_="DAY"),
        schema=[
            SimpleNamespace(name="day", field_type="DATE"),
            SimpleNamespace(name="v", field_type="STRING"),
        ],
    )


class PartitionClient(Client):
    """The target, created by the first statement that creates it; ``raced`` makes another
    writer create it just before this one's creation runs."""

    def __init__(self, *, exists: bool, raced: bool = False) -> None:
        super().__init__()
        self.metadata = partitioned() if exists else None
        self.raced = raced
        self.statements: list[tuple[str, str]] = []

    def get_table(self, name: str) -> SimpleNamespace:
        if self.metadata is None:
            raise NotFound(name)
        return self.metadata

    def query(self, sql: str, *, location: str | None = None, job_id: str, **_: object) -> Job:
        job = super().query(sql, location=location, job_id=job_id)
        self.statements.append((job_id, sql))
        if sql.startswith("CREATE TABLE"):
            if self.raced or self.metadata is not None:
                self.metadata = partitioned()
                job.result = lambda timeout=None: (_ for _ in ()).throw(  # type: ignore[method-assign]
                    Conflict("Already Exists: Table ss-dev-workspace:gold.revenue")
                )
            else:
                self.metadata = partitioned()
        return job


class PartitionBackend(Backend):
    """Records when the staged dates were computed and dropped, against the publication."""

    def __init__(self, client: PartitionClient, events: list[str]) -> None:
        super().__init__(client, "unused")
        self.events = events
        self.staged: list[dict[str, object]] = []

    def create_table(self, name: str, **values: object) -> ibis.expr.types.Table:
        self.events.append(f"stage {name}")
        self.staged.append({"name": name, **values})
        return ibis.table({"day": "date", "v": "string"}, name=name)

    def drop_table(self, name: str, **_: object) -> None:
        self.events.append(f"drop {name}")
        if self.drop_error is not None:
            raise self.drop_error

    drop_error: BaseException | None = None


def publish_days(monkeypatch, client: PartitionClient) -> tuple[list[str], Jobs]:
    events: list[str] = []
    jobs = Jobs((), "attempt1")
    backend = PartitionBackend(client, events)

    @contextmanager
    def publishing() -> Iterator[Jobs]:
        events.append("enter")
        yield jobs
        events.append("leave")

    warehouse(monkeypatch, backend).replace_date_partitions(
        address=ADDRESS,
        expression=ibis.table({"day": "date", "v": "string"}, name="source"),
        partition_column="day",
        partition_dates=[date(2026, 1, 1)],
        publishing=publishing,
    )
    assert backend.staged[0]["options"], "a staging table expires should its worker stop"
    return events, jobs


def test_a_partition_merge_computes_its_dates_before_it_enters_the_publication(monkeypatch):
    """Only the merge holds the publication, and with it the table's seat: computations of a
    wide fan-out run in parallel."""
    client = PartitionClient(exists=True)
    events, jobs = publish_days(monkeypatch, client)
    staging = events[0].removeprefix("stage ")
    assert staging.startswith("_segmentstream_revenue_")
    assert events == [f"stage {staging}", "enter", "leave", f"drop {staging}"]
    [(job_id, merge)] = client.statements
    assert job_id == "attempt1_m0" and jobs.registered == [("attempt1_m0", "EU")]
    assert merge.startswith(
        f"MERGE `ss-dev-workspace.gold.revenue` AS target\nUSING `ss-dev-workspace.gold.{staging}`"
    )


def test_a_missing_target_is_created_from_the_staged_dates(monkeypatch):
    client = PartitionClient(exists=False)
    events, jobs = publish_days(monkeypatch, client)
    staging = events[0].removeprefix("stage ")
    [(job_id, create)] = client.statements
    assert job_id == "attempt1_m0"
    assert create == (
        "CREATE TABLE `ss-dev-workspace.gold.revenue` PARTITION BY `day` AS SELECT `day`, `v` "
        f"FROM `ss-dev-workspace.gold.{staging}`"
    )
    assert events[1:] == ["enter", "leave", f"drop {staging}"]


def test_a_target_another_step_created_meanwhile_gets_the_dates_merged(monkeypatch):
    client = PartitionClient(exists=False, raced=True)
    _, jobs = publish_days(monkeypatch, client)
    assert [job_id for job_id, _ in client.statements] == ["attempt1_m0", "attempt1_m1"]
    assert client.statements[1][1].startswith("MERGE `ss-dev-workspace.gold.revenue`")
    assert jobs.registered == [("attempt1_m0", "EU"), ("attempt1_m1", "EU")]
    assert jobs.unknown == [], "the creation that met the other's table failed, so it ended"


# ---- a staging table that cannot be dropped never decides the write's outcome ---------------


def merge_days(
    monkeypatch, client: PartitionClient, drop_error: BaseException, entry: BaseException | None
) -> PartitionBackend:
    """Publishes a day whose staging drop fails with ``drop_error``; ``entry`` fails the
    publication's entry when given."""
    backend = PartitionBackend(client, [])
    backend.drop_error = drop_error

    @contextmanager
    def publishing() -> Iterator[Jobs]:
        if entry is not None:
            raise entry
        yield Jobs((), "attempt1")

    warehouse(monkeypatch, backend).replace_date_partitions(
        address=ADDRESS,
        expression=ibis.table({"day": "date", "v": "string"}, name="source"),
        partition_column="day",
        partition_dates=[date(2026, 1, 1)],
        publishing=publishing,
    )
    return backend


def test_a_retryable_failure_stays_retryable_when_its_staging_cannot_be_dropped(
    monkeypatch, caplog
):
    """Review of #1128, P2: no seat came free in time; the drop is then forbidden."""
    from segmentstream.engine.runner import PublicationUnavailable

    unavailable = PublicationUnavailable("No publication seat of gold.revenue came free in time")
    forbidden = Forbidden("Access Denied: Table ss-dev-workspace:gold._segmentstream_revenue")
    with pytest.raises(PublicationUnavailable) as raised:
        merge_days(monkeypatch, PartitionClient(exists=True), forbidden, unavailable)
    assert raised.value is unavailable and raised.value.transient
    assert "Could not drop warehouse staging table" in caplog.text
    assert "Access Denied" in caplog.text, "the cleanup's own failure is logged apart"


def test_a_final_failure_stays_final_when_its_staging_drop_fails_transiently(monkeypatch, caplog):
    """The target is not partitioned by the asset's day: no retry fixes that, whatever the drop
    met."""
    from google.api_core.exceptions import ServiceUnavailable

    client = PartitionClient(exists=True)
    client.metadata = SimpleNamespace(
        time_partitioning=None, schema=[SimpleNamespace(name="day", field_type="DATE")]
    )
    with pytest.raises(WarehouseMaterializationError, match="native daily") as raised:
        merge_days(monkeypatch, client, ServiceUnavailable("Service unavailable."), None)
    assert not raised.value.transient
    assert "Could not drop warehouse staging table" in caplog.text


def test_a_committed_merge_stands_when_its_staging_cannot_be_dropped(monkeypatch, caplog):
    client = PartitionClient(exists=True)
    backend = merge_days(monkeypatch, client, Forbidden("Access Denied"), None)
    [(job_id, merge)] = client.statements
    assert job_id == "attempt1_m0" and merge.startswith("MERGE")
    assert backend.staged[0]["options"], "the staging table it left expires on its own"
    assert "Could not drop warehouse staging table" in caplog.text
