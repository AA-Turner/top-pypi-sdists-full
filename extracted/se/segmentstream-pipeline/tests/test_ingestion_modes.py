from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pytest
from google.api_core.exceptions import Conflict, ServiceUnavailable
from test_bigquery_ingestion import (
    RecordingBigQueryClient,
    RecordingJob,
    adapter,
    address,
    package_for,
)

import segmentstream as s
from segmentstream.authoring._execution import adapt_result
from segmentstream.warehouse._bigquery_scopes import scope_predicate

SCHEMA = {"account": "string", "id": "int64", "day": "date"}


def scoped_asset(mode):
    @s.ingestion(tier=s.Tier.Bronze, mode=mode, schema=SCHEMA)
    def campaigns() -> s.IngestionBatch:
        return s.IngestionBatch([], scopes=({"account": "a"},))

    return campaigns


def test_empty_scope_is_an_authoritative_replacement(tmp_path: Path) -> None:
    asset = scoped_asset(s.IngestionMode.Latest(replace_by=("account",)))
    resource = adapt_result(asset, asset.function())
    client = RecordingBigQueryClient()
    result = adapter(client).ingest(
        address=address(),
        resource=resource,
        package=package_for(tmp_path, resource),
        partition_column=None,
        partition_dates=None,
    )
    assert result.row_count == 0
    assert not client.copies
    assert len(client.queries) == 1
    assert "target.`account` = @scope_0_0" in client.queries[0]
    assert "THEN DELETE" in client.queries[0]


def test_historical_replacement_intersects_scope_and_dates(tmp_path: Path) -> None:
    asset = scoped_asset(
        s.IngestionMode.Historical(
            replace_by=("account",),
            partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01"),
        )
    )
    resource = adapt_result(asset, asset.function())
    client = RecordingBigQueryClient()
    adapter(client).ingest(
        address=address(),
        resource=resource,
        package=package_for(tmp_path, resource),
        partition_column="day",
        partition_dates=[date(2026, 1, 1)],
    )
    query = client.queries[-1]
    assert "target.`account` = @scope_0_0" in query
    assert "AND target.`day` IN (DATE '2026-01-01')" in query


def test_scope_values_are_parameters_not_sql() -> None:
    value = "a' OR TRUE --"
    predicate, parameters = scope_predicate(({"account": value},))
    assert value not in predicate
    assert parameters[0].value == value


@pytest.mark.parametrize(
    "scopes",
    [
        ({"other": "a"},),
        ({"account": None},),
        ({"account": 1},),
        ({"account": "a"}, {"account": "a"}),
    ],
)
def test_invalid_scope_fails_before_consuming_rows(scopes) -> None:
    consumed = []

    def rows() -> Iterator[s.IngestionRow]:
        consumed.append(True)
        yield {"account": "a"}

    asset = scoped_asset(s.IngestionMode.Latest(replace_by=("account",)))
    with pytest.raises(s.IngestionDataError):
        adapt_result(asset, s.IngestionBatch(rows(), scopes=scopes))
    assert not consumed


def test_scoped_mode_requires_selection_even_for_empty_extract() -> None:
    asset = scoped_asset(s.IngestionMode.Latest(replace_by=("account",)))
    with pytest.raises(s.IngestionDataError, match="IngestionBatch"):
        adapt_result(asset, [])


def test_mode_cannot_be_combined_with_partitioning() -> None:
    with pytest.raises(s.AuthoringError, match="separate partitioning"):
        s.ingestion(
            tier=s.Tier.Bronze,
            mode=s.IngestionMode.Latest(),
            partitioning=s.Partitioning.Unpartitioned,
            schema=SCHEMA,
        )(lambda: [])


@pytest.mark.parametrize("mode", [s.IngestionMode.Latest(), s.IngestionMode.SnapshotHistory()])
def test_mixed_job_accepts_current_state_ingestions(mode) -> None:
    current = scoped_asset(mode)

    @s.ingestion(
        tier=s.Tier.Bronze,
        mode=s.IngestionMode.Historical(
            partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01")
        ),
        schema=SCHEMA,
    )
    def metrics() -> Iterator[s.IngestionRow]:
        yield from ()

    defs = s.definitions(
        assets=[current, metrics], jobs=[s.job("mixed", assets=[current, metrics])]
    )
    s.validate(defs)
    specs = {spec.key.to_user_string(): spec for spec in defs.resolve_all_asset_specs()}
    assert specs["bronze/campaigns"].partitions_def is None
    assert specs["bronze/metrics"].partitions_def is not None


def test_snapshot_metadata_uses_actual_time_and_stable_publication_identity() -> None:
    from datetime import UTC, datetime

    from segmentstream._ingestion._snapshot import observe

    asset = scoped_asset(s.IngestionMode.SnapshotHistory(scope_by=("account",)))
    resource = adapt_result(
        asset,
        s.IngestionBatch([{"account": "a", "id": 1, "day": None}], scopes=({"account": "a"},)),
    )
    resource.extraction_started_at = datetime(2026, 9, 18, 23, 59, tzinfo=UTC)
    observed = observe(resource, run_id="run-a", asset_key="bronze/campaigns")
    row = next(iter(observed))
    assert row["_snapshot_date"] == date(2026, 9, 18)
    assert row["_snapshot_at"] == resource.extraction_started_at
    retry = observe(
        adapt_result(asset, asset.function()), run_id="run-a", asset_key="bronze/campaigns"
    )
    another = observe(
        adapt_result(asset, asset.function()), run_id="run-b", asset_key="bronze/campaigns"
    )
    assert retry.snapshot.id == observed.snapshot.id
    assert another.snapshot.id != observed.snapshot.id


@pytest.mark.parametrize("daily", [False, True])
def test_snapshot_history_can_be_an_ordinary_model_input(daily) -> None:
    import ibis.expr.types as ir

    observations = scoped_asset(s.IngestionMode.SnapshotHistory(scope_by=("account",)))

    @s.model(
        tier=s.Tier.Silver,
        partitioning=(
            s.Partitioning.Daily(column="day", start_date="2026-01-01")
            if daily
            else s.Partitioning.Unpartitioned
        ),
        schema=SCHEMA,
    )
    def report(campaigns: ir.Table) -> ir.Table:
        return campaigns.select(*SCHEMA)

    defs = s.definitions(assets=[observations, report])
    s.validate(defs)
    graph = defs.resolve_asset_graph()
    assert observations.key in graph.get(report.key).parent_keys


def test_snapshot_metadata_columns_cannot_be_author_defined() -> None:
    with pytest.raises(s.AuthoringError, match="SDK-owned"):
        s.ingestion(
            tier=s.Tier.Bronze,
            mode=s.IngestionMode.SnapshotHistory(),
            key="campaigns",
            schema={"_snapshot_id": "string"},
        )(lambda: [])


def test_empty_snapshot_publishes_a_ledger_record(tmp_path: Path) -> None:
    from test_bigquery_ingestion import RecordingJob

    from segmentstream._ingestion._snapshot import observe

    class SnapshotClient(RecordingBigQueryClient):
        def query(self, query, **kwargs):
            if "BEGIN TRANSACTION" not in query:
                return super().query(query, **kwargs)
            self.queries.append(query)
            values = {p.name: p.value for p in kwargs["job_config"].query_parameters}
            return RecordingJob(
                kwargs["job_id"],
                [
                    {
                        "row_count": values["row_count"],
                        "byte_count": values["byte_count"],
                        "file_count": values["file_count"],
                        "schema_fingerprint": values["fingerprint"],
                    }
                ],
            )

    asset = scoped_asset(s.IngestionMode.SnapshotHistory(scope_by=("account",)))
    resource = observe(
        adapt_result(asset, asset.function()), run_id="r", asset_key="bronze/campaigns"
    )
    client = SnapshotClient()
    result = adapter(client).ingest(
        address=address(),
        resource=resource,
        package=package_for(tmp_path, resource),
        partition_column=None,
        partition_dates=None,
    )
    assert result.row_count == 0
    assert not client.copies
    query = client.queries[-1]
    assert "BEGIN TRANSACTION" in query and "COMMIT TRANSACTION" in query
    assert "__snapshots" in query
    assert "DELETE" not in query
    assert client.tables[address().qualified_name].time_partitioning.field == "_snapshot_date"


class AttemptJobs:
    """An attempt's publication jobs, registered with their location before submission."""

    def __init__(self, prefix: str, prior: tuple[tuple[str, str], ...] = ()) -> None:
        self.prefix, self._prior = prefix, prior
        self.registered: list[tuple[str, str]] = []
        self.ends: list[str] = []

    def prior(self) -> tuple[tuple[str, str], ...]:
        return self._prior

    def next_id(self, location: str) -> str:
        self.registered.append((f"{self.prefix}_m{len(self.registered)}", location))
        return self.registered[-1][0]

    def ended(self, job_id: str) -> None:
        self.ends.append(job_id)


class LosingSnapshotClient(RecordingBigQueryClient):
    """Named jobs once per id; loses a snapshot submission while ``lost`` is set."""

    lost = True

    def query(self, query, **kwargs):
        job_id = kwargs.get("job_id")
        if job_id is None:
            return super().query(query, **kwargs)
        if job_id in self.named_jobs:
            raise Conflict(job_id)
        if query == "SELECT 1":
            self.named_jobs[job_id] = RecordingJob(job_id, [{"f0_": 1}])
            return self.named_jobs[job_id]
        if self.lost:  # the worker dies between registering the job and submitting it
            raise ServiceUnavailable("lost before submission")
        self.queries.append(query)
        values = {p.name: p.value for p in kwargs["job_config"].query_parameters}
        ledger_row = {
            "row_count": values["row_count"],
            "byte_count": values["byte_count"],
            "file_count": values["file_count"],
            "schema_fingerprint": values["fingerprint"],
        }
        self.named_jobs[job_id] = RecordingJob(job_id, [ledger_row])
        return self.named_jobs[job_id]


def test_snapshot_jobs_are_named_by_each_attempt_not_by_the_observation(tmp_path: Path) -> None:
    """Round 5, finding 3: the observation's id is the same for every attempt of the step.

    Attempt 1 registered its snapshot job and died before submitting it; attempt 2 fills that id
    with a no-op job, then publishes the observation under an id of its own, so its submission
    meets no placeholder and its ledger row is read. The observation's id still guards the
    write inside the snapshot ledger.
    """
    from segmentstream._ingestion._snapshot import observe

    asset = scoped_asset(s.IngestionMode.SnapshotHistory(scope_by=("account",)))
    client = LosingSnapshotClient()

    def publish(jobs: AttemptJobs, turn: int) -> object:
        resource = observe(
            adapt_result(asset, asset.function()), run_id="r", asset_key="bronze/campaigns"
        )

        @contextmanager
        def publishing():
            yield jobs

        return adapter(client).ingest(
            address=address(),
            resource=resource,
            package=package_for(tmp_path / f"attempt-{turn}", resource),
            partition_column=None,
            partition_dates=None,
            publishing=publishing,
        )

    first = AttemptJobs("attempt1")
    with pytest.raises(s.WarehouseMaterializationError) as lost:
        publish(first, 1)
    assert isinstance(lost.value.__cause__, ServiceUnavailable)
    assert first.registered == [("attempt1_m0", "EU")]
    assert first.ends == [], "a 503 leaves open whether BigQuery accepted the job"
    client.lost = False
    second = AttemptJobs("attempt2", prior=tuple(first.registered))
    result = publish(second, 2)
    assert client.named_jobs["attempt1_m0"].result() == [{"f0_": 1}], "filled with a no-op"
    assert second.registered == [("attempt2_m0", "EU")] and second.ends == ["attempt2_m0"]
    assert result.load_job_ids == ("attempt2_m0",) and result.row_count == 0
    assert "__snapshots" in client.queries[-1], "the observation was submitted and its row read"


def test_publication_retries_only_confirmed_transient_failures() -> None:
    from segmentstream.warehouse._bigquery_snapshots import _publish_query

    class Job:
        def __init__(self, failure):
            self.error_result = failure

        def result(self):
            if self.error_result:
                raise RuntimeError("confirmed failure")
            return [{"ok": True}]

    class Client:
        def __init__(self):
            self.ids = []

        def query(self, query, **kwargs):
            self.ids.append(kwargs["job_id"])
            assert kwargs["job_retry"] is None
            return Job({"reason": "backendError"} if len(self.ids) == 1 else None)

    client = Client()
    _, rows = _publish_query(
        client,
        query="query",
        location="EU",
        job_ids=lambda attempt: f"stable_{attempt}",
        job_config=None,
    )
    assert client.ids == ["stable_0", "stable_1"]
    assert rows == [{"ok": True}]


def test_a_snapshot_publication_reports_each_job_that_ended() -> None:
    """The job that failed for good and the one that succeeded ended; a wait that failed while
    the job ran leaves the job's end unknown."""
    from segmentstream.warehouse._bigquery_snapshots import _publish_query
    from segmentstream.warehouse._publication import LocatedJobs

    class Job:
        def __init__(self, state: str, failure: dict[str, str] | None) -> None:
            self.state, self.error_result = state, failure

        def result(self) -> list[object]:
            if self.state != "DONE":
                raise ConnectionError("Connection aborted.")
            if self.error_result:
                raise RuntimeError("confirmed failure")
            return [{"ok": True}]

    class Client:
        def __init__(self, *jobs: Job) -> None:
            self.jobs = list(jobs)

        def query(self, query, **kwargs):
            return self.jobs.pop(0)

    def publish(client: Client) -> AttemptJobs:
        jobs = AttemptJobs("attempt1")
        try:
            _publish_query(
                client,
                query="query",
                location="EU",
                job_ids=lambda attempt: jobs.next_id("EU"),
                job_config=None,
                jobs=LocatedJobs(jobs, "EU"),
            )
        except (ConnectionError, RuntimeError):
            pass
        return jobs

    retried = publish(Client(Job("DONE", {"reason": "backendError"}), Job("DONE", None)))
    assert retried.ends == ["attempt1_m0", "attempt1_m1"]
    running = publish(Client(Job("RUNNING", None)))
    assert running.registered == [("attempt1_m0", "EU")] and running.ends == []


def test_out_of_scope_rows_prevent_target_publication(tmp_path: Path) -> None:
    from test_bigquery_ingestion import RecordingJob

    class Client(RecordingBigQueryClient):
        def query(self, query, **kwargs):
            if "IS NOT TRUE" in query:
                return RecordingJob("invalid", [object()])
            return super().query(query, **kwargs)

    asset = scoped_asset(s.IngestionMode.Latest(replace_by=("account",)))
    resource = adapt_result(
        asset,
        s.IngestionBatch([{"account": "b", "id": 1, "day": None}], scopes=({"account": "a"},)),
    )
    client = Client()
    with pytest.raises(s.WarehouseMaterializationError, match="outside"):
        adapter(client).ingest(
            address=address(),
            resource=resource,
            package=package_for(tmp_path, resource),
            partition_column=None,
            partition_dates=None,
        )
    assert not client.copies
    assert address().qualified_name not in client.tables
