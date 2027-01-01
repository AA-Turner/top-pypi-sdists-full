"""Atomic observation publication, including empty observations."""

import json
from collections.abc import Callable
from typing import Any

from segmentstream.warehouse._ingestion import IngestionResult, StagedRows
from segmentstream.warehouse._journal import COMMIT, Journal
from segmentstream.warehouse._publication import LocatedJobs, awaiting, start_job
from segmentstream.warehouse._relations import RelationAddress


def publish_snapshot(
    client: Any,
    *,
    location: str | None,
    staging: RelationAddress,
    target: RelationAddress,
    staged: StagedRows,
    jobs: LocatedJobs | None = None,
    journal: Journal | None = None,
    journal_location: Callable[[], str | None] | None = None,
) -> IngestionResult:
    """Publishes the observation once, however often its publication is repeated.

    The observation's own id guards it inside the transactional snapshot ledger, which records
    the staged totals: an observation loaded over several calls records all of them. Its jobs run
    under ids of the publication's when there is one, a fresh one per try, in the publication's
    location; otherwise under ids derived from the observation's id. Under a step's journal each
    try is a call of the journal, so a later leg waits on the one that ran when its leg ended.
    """
    from google.cloud import bigquery as bq

    snapshot = staged.snapshot
    assert snapshot is not None
    ledger = f"{target.qualified_name}__snapshots"
    columns = ", ".join(f"`{name}`" for name in staged.schema.names)
    query = f"""
CREATE TABLE IF NOT EXISTS `{ledger}` (
  snapshot_id STRING NOT NULL, snapshot_at TIMESTAMP NOT NULL,
  completed_at TIMESTAMP NOT NULL, scopes JSON,
  row_count INT64, byte_count INT64, file_count INT64, schema_fingerprint STRING
);
BEGIN TRANSACTION;
IF NOT EXISTS (SELECT 1 FROM `{ledger}` WHERE snapshot_id = @snapshot_id) THEN
  INSERT INTO `{target.qualified_name}` ({columns})
  SELECT {columns} FROM `{staging.qualified_name}`;
  INSERT INTO `{ledger}` VALUES (
    @snapshot_id, @snapshot_at, CURRENT_TIMESTAMP(), PARSE_JSON(@scopes),
    @row_count, @byte_count, @file_count, @fingerprint
  );
END IF;
COMMIT TRANSACTION;
SELECT row_count, byte_count, file_count, schema_fingerprint
FROM `{ledger}` WHERE snapshot_id = @snapshot_id;
"""
    parameters = [
        bq.ScalarQueryParameter("snapshot_id", "STRING", snapshot.id),
        bq.ScalarQueryParameter("snapshot_at", "TIMESTAMP", snapshot.started_at),
        bq.ScalarQueryParameter(
            "scopes",
            "STRING",
            json.dumps([dict(scope) for scope in staged.scopes] or [{}]),
        ),
        bq.ScalarQueryParameter("row_count", "INT64", staged.row_count),
        bq.ScalarQueryParameter("byte_count", "INT64", staged.byte_count),
        bq.ScalarQueryParameter("file_count", "INT64", staged.file_count),
        bq.ScalarQueryParameter("fingerprint", "STRING", staged.schema_fingerprint),
    ]
    job_config = bq.QueryJobConfig(query_parameters=parameters)
    if journal is not None:
        return _journaled_publication(
            client,
            journal,
            query=query,
            text=f"{query}\n{json.dumps(_parameter_values(parameters), sort_keys=True)}",
            location=journal_location or (lambda: location),
            job_config=job_config,
            jobs=jobs,
        )
    # Reconcile publication retries, including a lost response after commit.
    # Never blindly submit the same observation under a fresh job ID.
    if jobs is None:
        base = f"segmentstream_snapshot_{snapshot.id}"

        def job_ids(attempt: int) -> str:
            return f"{base}_{attempt}"
    else:
        location = jobs.location

        def job_ids(attempt: int) -> str:
            return jobs.next_id()

    job, rows = _publish_query(
        client,
        query=query,
        location=location,
        job_ids=job_ids,
        job_config=job_config,
        jobs=jobs,
    )
    if len(rows) != 1:
        raise RuntimeError("Snapshot publication did not produce exactly one ledger record.")
    row = rows[0]
    return IngestionResult(
        row_count=int(row["row_count"]),
        byte_count=int(row["byte_count"]),
        file_count=int(row["file_count"]),
        schema_fingerprint=row["schema_fingerprint"],
        load_job_ids=(job.job_id,),
    )


#: The failures of a snapshot's publication job after which it is tried again under a new id.
_RETRIED_REASONS = frozenset(
    {
        "backendError",
        "internalError",
        "jobBackendError",
        "rateLimitExceeded",
        "jobRateLimitExceeded",
    }
)


def _journaled_publication(
    client: Any,
    journal: Journal,
    *,
    query: str,
    text: str,
    location: Callable[[], str | None],
    job_config: Any,
    jobs: LocatedJobs | None,
) -> IngestionResult:
    """The snapshot's publication as calls of the step's journal, one per try.

    As unjournaled, a try whose job BigQuery says failed for one of :data:`_RETRIED_REASONS` is
    followed by another under a new id, at most three in all: only a job known to run no more
    lets another be submitted. A try whose request failed while its job may run is no failed
    job; the journal reconciles it under its own id, or raises with its end unknown, and no
    other try follows. A later leg replays the tries that ended from the journal and waits on
    the one that ran.
    """

    def start(job_id: str, where: str | None, **bound: Any) -> Any:
        # In a leg, ``bound`` is the retry and timeout the journal gives the submission.
        return client.query(
            query, location=where, job_id=job_id, job_config=job_config, job_retry=None, **bound
        )

    def recorded(job: Any, rows: Any) -> tuple[list[Any], IngestionResult]:
        found = list(rows)
        if len(found) != 1:
            raise RuntimeError("Snapshot publication did not produce exactly one ledger record.")
        row = found[0]
        value = [
            int(row["row_count"]),
            int(row["byte_count"]),
            int(row["file_count"]),
            str(row["schema_fingerprint"]),
        ]
        return value, _result(value, _job_id(job))

    for attempt in range(3):
        number = journal.position
        try:
            result: IngestionResult = journal.call_job(
                client,
                COMMIT,
                text,
                statement=lambda: query,
                location=location,
                complete=recorded,
                answer=lambda value, job: _result(value, job[0]),
                publication=jobs,
                start=start,
            )
            return result
        except Exception:
            if attempt == 2 or journal.job_failure(number) not in _RETRIED_REASONS:
                raise
    raise AssertionError("Unreachable snapshot publication state")


def _result(value: list[Any], job_id: str) -> IngestionResult:
    row_count, byte_count, file_count, fingerprint = value
    return IngestionResult(
        row_count=int(row_count),
        byte_count=int(byte_count),
        file_count=int(file_count),
        schema_fingerprint=str(fingerprint),
        load_job_ids=(job_id,),
    )


def _job_id(job: Any) -> str:
    return str(getattr(job, "job_id", None) or getattr(job, "id", ""))


def _parameter_values(parameters: list[Any]) -> dict[str, str]:
    """What the publication's parameters say, for its fingerprint."""
    return {parameter.name: str(parameter.value) for parameter in parameters}


def _publish_query(
    client: Any,
    *,
    query: str,
    location: str | None,
    job_ids: Callable[[int], str],
    job_config: Any,
    jobs: LocatedJobs | None = None,
) -> tuple[Any, list[Any]]:
    """Runs the publication's query, under a new id after a confirmed transient failure.

    ``jobs``, the publication's, hears of every job known to have ended.
    """

    def start(job_id: str) -> Any:
        return client.query(
            query, location=location, job_id=job_id, job_config=job_config, job_retry=None
        )

    for attempt in range(3):
        attempt_id = job_ids(attempt)
        job = start_job(client, attempt_id, location, start, jobs)
        try:
            with awaiting(attempt_id, job, jobs):
                return job, list(job.result())
        except Exception:
            # Only a confirmed failed job permits a new ID. Ambiguous submission,
            # transport failure, or timeout is reconciled using the same ID later.
            failure = job.error_result
            if attempt == 2 or not failure or failure.get("reason") not in _RETRIED_REASONS:
                raise
    raise AssertionError("Unreachable snapshot publication state")
