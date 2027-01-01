from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import Any
from uuid import uuid4

import ibis
import ibis.expr.datatypes as dt

from segmentstream import _deadline
from segmentstream._ingestion import IngestionResource, SchemaEvolution
from segmentstream._ingestion._snapshot import SNAPSHOT_SCHEMA
from segmentstream._ingestion._spool import SpoolFile, SpoolPackage
from segmentstream.warehouse._bigquery_partition_merge import (
    date_partition_merge_sql,
    date_partition_predicate_sql,
)
from segmentstream.warehouse._bigquery_scopes import scope_predicate
from segmentstream.warehouse._errors import (
    TransientWarehouseError,
    WarehouseMaterializationError,
)
from segmentstream.warehouse._ingestion import (
    IngestionResult,
    StagedRows,
    ingestion_failures,
    storage_partitions,
    validate_partition_arguments,
)
from segmentstream.warehouse._journal import COMMIT, QUERY, Journal
from segmentstream.warehouse._leg import CLEANUP_SECONDS, send_within
from segmentstream.warehouse._partitions import normalize_partition_dates
from segmentstream.warehouse._publication import (
    LocatedJobs,
    PublicationJobs,
    await_prior,
    resolve_location,
    start_job,
    submit,
)
from segmentstream.warehouse._relations import RelationAddress

#: How long a staging table outlives the last leg that wrote it, should nothing drop it.
STAGING_LIFETIME = timedelta(hours=24)


class BigQueryIngestionAdapter:
    """Stages an ingestion's rows beside its target, validates them, then publishes them.

    An attempt's staging table and its load jobs are named from the attempt's key, so an
    ingestion written over several calls and legs (see :mod:`._ingestion_legs`) finds in each
    leg what the earlier ones wrote, and a load whose answer was lost is waited on by its id
    rather than loaded twice. :meth:`ingest` is one call whose rows are spooled whole.
    """

    def __init__(
        self,
        *,
        backend: Any,
        location: str | None,
        journal: Callable[[], Journal | None] | None = None,
    ) -> None:
        self._client = backend.client
        self._location = location
        self._job_location: str | None = location
        #: The step's journal, when its caller binds one around the ingestion's final phase:
        #: the validation queries and the publish are then calls of it, so a leg that ends
        #: while one runs is resumed by the next leg from what the journal recorded.
        self._journal = journal or (lambda: None)

    def ingest(
        self,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        package: SpoolPackage,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
    ) -> IngestionResult:
        validate_partition_arguments(
            resource.schema,
            partition_column=partition_column,
            partition_dates=partition_dates,
        )
        if partition_dates is not None:
            partition_dates = normalize_partition_dates(partition_dates)
            if not partition_dates:
                return IngestionResult(
                    row_count=0,
                    byte_count=0,
                    file_count=0,
                    schema_fingerprint=package.schema_fingerprint,
                    load_job_ids=(),
                )
        partition_column, partition_dates = storage_partitions(
            resource.snapshot, partition_column, partition_dates
        )
        staged = StagedRows.of(resource, package)
        key = uuid4().hex
        staging = self.staging_table(address, key)
        try:
            with ingestion_failures(staged.name, address):
                return self._ingest_package(
                    address,
                    key,
                    staging,
                    staged,
                    package,
                    partition_column,
                    partition_dates,
                    publishing,
                )
        finally:
            # The ingestion's own outcome stands, success or failure; a staging table that
            # cannot be dropped expires on its own (see create_staging).
            self.drop_staging(staging)

    def _ingest_package(
        self,
        address: RelationAddress,
        key: str,
        staging: RelationAddress,
        staged: StagedRows,
        package: SpoolPackage,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None,
    ) -> IngestionResult:
        self.create_staging(staging, staged.schema)
        load_job_ids = [
            self.load_staging(
                staging, staged.schema, spooled, self.load_job_id(address, key, 1, number)
            )
            for number, spooled in enumerate(package.files)
        ]
        self.check_staged_count(staging, staged.row_count, name=staged.name)
        self.validate_staging(staging, staged, partition_column, partition_dates)
        return self.publish_staging(
            staging,
            address,
            staged,
            partition_column,
            partition_dates,
            publishing,
            load_job_ids,
        )

    # ---- an attempt's staging table, named from its key --------------------------------------

    def staging_table(self, address: RelationAddress, key: str) -> RelationAddress:
        """The attempt's staging table beside ``address``, named from the key and the target."""
        suffix = _attempt_digest(address, key)
        prefix = "_segmentstream_ingestion_"
        maximum_source_length = 1_024 - len(prefix) - len(suffix) - 1
        return RelationAddress(
            catalog=address.catalog,
            namespace=address.namespace,
            name=f"{prefix}{address.name[:maximum_source_length]}_{suffix}",
        )

    def load_job_id(self, address: RelationAddress, key: str, leg: int, number: int) -> str:
        """The id of the leg's ``number``-th load into the attempt's staging table."""
        return f"segmentstream_ingestion_load_{_attempt_digest(address, key)}_l{leg}_f{number}"

    def create_staging(self, staging: RelationAddress, schema: ibis.Schema) -> None:
        """Creates the staging table, expiring in 24 hours unless a leg extends it.

        A table already under the name is taken only when it holds no rows: the client's retry
        of a creation whose answer was lost finds it so.

        These steps raise the client's own errors; callers turn them into warehouse errors with
        :func:`ingestion_failures`.
        """
        from google.api_core.exceptions import Conflict

        bq = _bigquery()
        table = bq.Table(staging.qualified_name, schema=_bigquery_schema(schema))
        table.expires = datetime.now(UTC) + STAGING_LIFETIME
        try:
            self._client.create_table(table)
        except Conflict:
            found = int(self._client.get_table(staging.qualified_name).num_rows or 0)
            if found:
                raise TransientWarehouseError(
                    f"Warehouse staging table {staging.qualified_name} already holds {found:,} "
                    "rows before this attempt loaded any."
                ) from None

    def find_staging(self, staging: RelationAddress) -> None:
        """Finds the table an earlier leg of the attempt created; a missing one fails retryably,
        and the retry stages its rows anew."""
        try:
            self._client.get_table(staging.qualified_name)
        except Exception as error:
            if getattr(error, "code", None) != 404:
                raise
            raise TransientWarehouseError(
                f"Warehouse staging table {staging.qualified_name}, which an earlier leg of this "
                "attempt created, is gone."
            ) from error

    def load_staging(
        self, staging: RelationAddress, schema: ibis.Schema, spooled: SpoolFile, job_id: str
    ) -> str:
        """Appends the file's rows to the staging table under ``job_id`` and waits for the load.

        When BigQuery knows the id already, the file was submitted before (a lost answer): the
        warehouse waits on that job, and never loads the file twice (see :func:`start_job`).

        The load never creates its table: every caller creates staging (or finds it created)
        first, and a load that outlives its attempt (its polling failed, and the attempt dropped
        staging) fails when it runs rather than re-creating the table without its expiry.

        A gzip-compressed file (an ingestion leg's) loads under the same configuration: BigQuery
        reads gzip newline-delimited JSON and tells it from plain by its content, and a load job
        has no setting for it. ``spooled.size`` is what the file holds on disk, which is what the
        upload sends.
        """
        bq = _bigquery()
        configuration = bq.LoadJobConfig(
            schema=_bigquery_schema(schema),
            source_format=bq.SourceFormat.NEWLINE_DELIMITED_JSON,
            create_disposition=bq.CreateDisposition.CREATE_NEVER,
            write_disposition=bq.WriteDisposition.WRITE_APPEND,
            autodetect=False,
            ignore_unknown_values=False,
        )
        location = self._location_of(staging)

        def start(job_id: str) -> Any:
            with spooled.path.open("rb") as stream:
                return self._client.load_table_from_file(
                    stream,
                    staging.qualified_name,
                    size=spooled.size,
                    rewind=False,
                    location=location,
                    job_config=configuration,
                    job_id=job_id,
                )

        job = start_job(self._client, job_id, location, start)
        job.result()
        return _job_id(job)

    def check_staged_count(self, staging: RelationAddress, expected: int, *, name: str) -> None:
        """Fails, retryably and with both numbers, unless the table holds ``expected`` rows."""
        staged = int(self._client.get_table(staging.qualified_name).num_rows or 0)
        if staged != expected:
            raise TransientWarehouseError(
                f"Warehouse staging for resource {name!r} holds {staged:,} rows, but "
                f"{expected:,} were extracted and loaded into it."
            )

    def extend_staging(self, staging: RelationAddress) -> None:
        """Pushes the staging table's expiry to 24 hours from now, for the legs still to come.

        Within a deadline (a leg's), its requests keep to :data:`CLEANUP_SECONDS` from now and
        never past what the leg affords before its outcome is recorded (:func:`send_within`).
        """
        name = staging.qualified_name
        deadline = _deadline.current()
        if deadline is None:
            table = self._client.get_table(name)
            table.expires = datetime.now(UTC) + STAGING_LIFETIME
            self._client.update_table(table, ["expires"])
            return
        ending = deadline.ending(CLEANUP_SECONDS)
        table = send_within(
            ending,
            lambda left: self._client.get_table(name, retry=None, timeout=left),
            what=f"look up warehouse staging table {name}",
        )
        table.expires = datetime.now(UTC) + STAGING_LIFETIME
        send_within(
            ending,
            lambda left: self._client.update_table(table, ["expires"], retry=None, timeout=left),
            what=f"extend warehouse staging table {name}",
        )

    def drop_staging(self, staging: RelationAddress) -> None:
        """Drops the staging table. It never raises: the ingestion's own outcome is what its
        caller sees; a table that cannot be dropped expires on its own. Within a deadline (a
        leg's), the drop keeps to :data:`CLEANUP_SECONDS` from now, as :meth:`extend_staging`
        does."""
        name = staging.qualified_name
        try:
            deadline = _deadline.current()
            if deadline is None:
                self._client.delete_table(name, not_found_ok=True)
            else:
                send_within(
                    deadline.ending(CLEANUP_SECONDS),
                    lambda left: self._client.delete_table(
                        name, not_found_ok=True, retry=None, timeout=left
                    ),
                    what=f"drop warehouse staging table {name}",
                )
        except Exception:
            logging.getLogger(__name__).exception(
                "Could not drop ingestion staging table %s; it expires on its own",
                staging.qualified_name,
            )

    # ---- validation and publication, each a step a caller can wrap -----------------------

    def validate_staging(
        self,
        staging: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
    ) -> None:
        """Validates the whole staging table before it may publish, one query per check: today's
        checks, run once over every row the attempt staged."""
        if staged.row_count and staged.primary_key:
            self.validate_no_null_keys(staging, staged.primary_key)
            self.validate_unique_keys(staging, staged.primary_key)
        if staged.row_count and partition_column is not None:
            if partition_dates is None:
                raise AssertionError("A partitioned ingestion must have selected dates.")
            self.validate_partition_values(staging, partition_column, partition_dates)
        if staged.row_count and staged.scopes:
            self.validate_scope_membership(staging, staged.scopes)

    def publish_staging(
        self,
        staging: RelationAddress,
        address: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None,
        load_job_ids: Sequence[str],
    ) -> IngestionResult:
        """Reconciles the target and writes the staged rows into it, inside ``publishing``.

        ``publishing``, when given, is entered around the writes to the target, and an error
        it raises on entry stops the ingestion before the target changes. A snapshot reports
        what its ledger recorded; a replacement, the staged totals and every job's id.
        """
        job_ids = list(load_job_ids)
        with publishing() if publishing is not None else nullcontext() as jobs:
            snapshot_result = self._publish_target(
                staging,
                address,
                staged,
                partition_column,
                partition_dates,
                jobs,
                job_ids,
            )
        if snapshot_result is not None:
            return snapshot_result
        return IngestionResult(
            row_count=staged.row_count,
            byte_count=staged.byte_count,
            file_count=staged.file_count,
            schema_fingerprint=staged.schema_fingerprint,
            load_job_ids=tuple(job_ids),
        )

    def _location_of(self, staging: RelationAddress) -> str:
        """The one location the attempt's load jobs run and are looked up in."""
        if self._job_location is None:
            self._job_location = resolve_location(
                self._client, self._location, staging.catalog, staging.namespace
            )
        return self._job_location

    def _publish_target(
        self,
        staging_address: RelationAddress,
        address: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        jobs: PublicationJobs | None,
        load_job_ids: list[str],
    ) -> IngestionResult | None:
        """Reconciles the target and publishes the staged rows into it: its every write.

        With ``jobs``, every job it submits runs in one location resolved first, and it waits
        until every job an older publisher registered has ended before the first of them.
        Returns a snapshot's result; a replacement's job id is appended to ``load_job_ids``.
        """
        located: LocatedJobs | None = None
        journal = self._journal()
        if jobs is not None:
            location = resolve_location(
                self._client, self._location, address.catalog, address.namespace
            )
            located = LocatedJobs(jobs, location)
            await_prior(self._client, jobs, None if journal is None else journal.wait)
        # Read afresh in every leg: what they decide (create the target, add columns) is done
        # once and found done by a later leg, and the jobs that follow are the same either way.
        target = self._optional_table(address)
        created = False
        if target is None:
            target = self._create_target(
                address,
                staged.schema,
                partition_column=partition_column,
            )
            created = target is not None
            if target is None:
                # Days of a wide fan-out can all find the target missing; one creates it, and
                # the others write into it as into any existing target.
                target = self._client.get_table(address.qualified_name)
        if not created:
            _validate_target_partitioning(
                target,
                address=address,
                partition_column=partition_column,
                snapshot=staged.snapshot is not None,
            )
            target = self._reconcile_schema(
                target,
                address=address,
                schema=staged.schema,
                evolution=staged.schema_evolution,
            )
        if staged.snapshot is not None:
            from segmentstream.warehouse._bigquery_snapshots import publish_snapshot

            return publish_snapshot(
                self._client,
                location=self._location,
                staging=staging_address,
                target=address,
                staged=staged,
                jobs=located,
                journal=journal,
                journal_location=None
                if journal is None
                else partial(self._journal_location, journal, staging_address),
            )
        load_job_ids.append(
            self._publish(
                staging_address, address, staged, partition_column, partition_dates, located
            )
        )
        return None

    def _publish(
        self,
        staging: RelationAddress,
        target: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        jobs: LocatedJobs | None = None,
    ) -> str:
        if staged.scopes:
            return self._replace_scopes(
                staging, target, staged, partition_column, partition_dates, jobs
            )
        if partition_column is None:
            return self._replace_table(staging, target, jobs)
        assert partition_dates is not None
        return self._replace_partitions(
            staging,
            target,
            schema=staged.schema,
            partition_column=partition_column,
            partition_dates=partition_dates,
            jobs=jobs,
        )

    def _mutate(
        self,
        jobs: LocatedJobs | None,
        prefix: str,
        start: Callable[..., Any],
        *,
        text: str,
        staging: RelationAddress,
    ) -> str:
        """Runs one job that mutates the target, under the publication's id when there is one.

        Under a journal it is a call (``text`` is what it fingerprints), asked for again in a
        later leg and adopted there when it still runs.
        """
        journal = self._journal()
        if journal is not None:
            ids: list[str] = []

            def finished(job: Any, rows: Any) -> tuple[None, None]:
                ids.append(_job_id(job))
                return None, None

            def replayed(value: Any, job: tuple[str, str]) -> None:
                ids.append(job[0])

            journal.call_job(
                self._client,
                COMMIT,
                text,
                statement=lambda: text,
                location=lambda: self._journal_location(journal, staging),
                complete=finished,
                answer=replayed,
                publication=jobs,
                start=lambda job_id, location, **bound: start(
                    job_id=job_id, location=location, **bound
                ),
            )
            return ids[0]
        if jobs is None:
            job = start(job_id_prefix=prefix, location=self._location)
            job.result()
            return _job_id(job)
        location = jobs.location
        return _job_id(
            submit(self._client, jobs, lambda job_id: start(job_id=job_id, location=location))
        )

    def validate_scope_membership(
        self, staging: RelationAddress, scopes: Sequence[Mapping[str, str | int]]
    ) -> None:
        """Every staged row falls inside the declared replacement scopes."""
        predicate, parameters = scope_predicate(scopes)
        query = f"SELECT 1 FROM `{staging.qualified_name}` WHERE ({predicate}) IS NOT TRUE LIMIT 1"
        configuration = _bigquery().QueryJobConfig(query_parameters=parameters)
        journal = self._journal()
        if journal is not None:
            outside = self._journaled_has_rows(
                journal,
                staging,
                f"{query}\n{json.dumps([dict(scope) for scope in scopes], sort_keys=True)}",
                lambda job_id, location, **bound: self._client.query(
                    query,
                    location=location,
                    job_id=job_id,
                    job_config=configuration,
                    job_retry=None,
                    **bound,
                ),
            )
        else:
            job = self._client.query(query, location=self._location, job_config=configuration)
            outside = bool(list(job.result()))
        if outside:
            raise WarehouseMaterializationError(
                "Rows fall outside the declared replacement scopes."
            )

    def _replace_scopes(
        self,
        staging: RelationAddress,
        target: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        jobs: LocatedJobs | None = None,
    ) -> str:
        predicate, parameters = scope_predicate(staged.scopes, alias="target")
        if partition_column is not None:
            assert partition_dates is not None
            predicate += " AND " + date_partition_predicate_sql(
                partition_column, partition_dates, alias="target"
            )
        columns = ", ".join(_quoted_identifier(name) for name in staged.schema.names)
        values = ", ".join(f"source.{_quoted_identifier(name)}" for name in staged.schema.names)
        query = (
            f"MERGE `{target.qualified_name}` AS target "
            f"USING `{staging.qualified_name}` AS source ON FALSE "
            f"WHEN NOT MATCHED BY SOURCE AND {predicate} THEN DELETE "
            f"WHEN NOT MATCHED THEN INSERT ({columns}) VALUES ({values})"
        )
        configuration = _bigquery().QueryJobConfig(query_parameters=parameters)
        return self._mutate(
            jobs,
            "segmentstream_ingestion_scope_",
            lambda **job: self._client.query(query, job_config=configuration, **_named(job)),
            text=f"{query}\n{json.dumps([dict(scope) for scope in staged.scopes], sort_keys=True)}",
            staging=staging,
        )

    def validate_no_null_keys(self, staging: RelationAddress, primary_key: Sequence[str]) -> None:
        """No staged row has a null primary-key column."""
        keys = [_quoted_identifier(column) for column in primary_key]
        null_predicate = " OR ".join(f"{column} IS NULL" for column in keys)
        if self._query_has_rows(
            f"SELECT 1 FROM {_quoted_relation(staging)} WHERE {null_predicate} LIMIT 1", staging
        ):
            raise WarehouseMaterializationError(
                "Warehouse staging data contains a null ingestion primary key."
            )

    def validate_unique_keys(self, staging: RelationAddress, primary_key: Sequence[str]) -> None:
        """No two staged rows share a primary key."""
        key_list = ", ".join(_quoted_identifier(column) for column in primary_key)
        if self._query_has_rows(
            f"SELECT 1 FROM {_quoted_relation(staging)} GROUP BY {key_list} "
            "HAVING COUNT(*) > 1 LIMIT 1",
            staging,
        ):
            raise WarehouseMaterializationError(
                "Warehouse staging data contains duplicate ingestion primary keys."
            )

    def validate_partition_values(
        self,
        staging: RelationAddress,
        partition_column: str,
        partition_dates: Sequence[date],
    ) -> None:
        """Every staged row falls on one of the selected dates."""
        target = _quoted_relation(staging)
        column = _quoted_identifier(partition_column)
        query = (
            f"SELECT 1 FROM {target} WHERE {column} IS NULL "
            f"OR NOT ({date_partition_predicate_sql(partition_column, partition_dates)}) LIMIT 1"
        )
        if self._query_has_rows(query, staging):
            raise WarehouseMaterializationError(
                "Warehouse staging data contains rows outside the assigned date partitions."
            )

    def _query_has_rows(self, query: str, staging: RelationAddress) -> bool:
        journal = self._journal()
        if journal is not None:
            return self._journaled_has_rows(
                journal,
                staging,
                query,
                lambda job_id, location, **bound: self._client.query(
                    query, location=location, job_id=job_id, job_retry=None, **bound
                ),
            )
        job = self._client.query(query, location=self._location)
        return next(iter(job.result()), None) is not None

    def _journaled_has_rows(
        self,
        journal: Journal,
        staging: RelationAddress,
        text: str,
        start: Callable[..., Any],
    ) -> bool:
        """A validation query as a call of the journal: whether it found a row, recorded."""

        def found(job: Any, rows: Any) -> tuple[bool, bool]:
            any_row = next(iter(rows), None) is not None
            return any_row, any_row

        return bool(
            journal.call_job(
                self._client,
                QUERY,
                text,
                statement=lambda: text,
                location=lambda: self._journal_location(journal, staging),
                complete=found,
                answer=lambda recorded, job: bool(recorded),
                start=start,
            )
        )

    def _journal_location(self, journal: Journal, staging: RelationAddress) -> str | None:
        """Where the journal's jobs run: the configured location, else the staging dataset's."""
        return journal.location(lambda: self._location_of(staging))

    def _optional_table(self, address: RelationAddress) -> Any | None:
        try:
            return self._client.get_table(address.qualified_name)
        except Exception as error:
            if getattr(error, "code", None) == 404:
                return None
            raise

    def _create_target(
        self,
        address: RelationAddress,
        schema: ibis.Schema,
        *,
        partition_column: str | None,
    ) -> Any | None:
        """Creates the target; None when another writer created it since it was found missing."""
        from google.api_core.exceptions import Conflict

        bq = _bigquery()
        table = bq.Table(address.qualified_name, schema=_bigquery_schema(schema))
        if partition_column is not None:
            table.time_partitioning = bq.TimePartitioning(
                type_=bq.TimePartitioningType.DAY,
                field=partition_column,
            )
        try:
            return self._client.create_table(table)
        except Conflict:
            return None

    def _reconcile_schema(
        self,
        table: Any,
        *,
        address: RelationAddress,
        schema: ibis.Schema,
        evolution: SchemaEvolution,
    ) -> Any:
        expected = _bigquery_schema(schema)
        additions = _schema_additions(
            actual=table.schema,
            expected=expected,
            evolution=evolution,
            address=address,
        )
        if not additions:
            return table
        table.schema = [*table.schema, *additions]
        return self._client.update_table(table, ["schema"])

    def _replace_table(
        self,
        staging: RelationAddress,
        target: RelationAddress,
        jobs: LocatedJobs | None = None,
    ) -> str:
        bq = _bigquery()
        configuration = bq.CopyJobConfig(write_disposition=bq.WriteDisposition.WRITE_TRUNCATE)
        return self._mutate(
            jobs,
            "segmentstream_ingestion_replace_",
            lambda **job: self._client.copy_table(
                staging.qualified_name,
                target.qualified_name,
                job_config=configuration,
                **job,
            ),
            text=f"COPY `{staging.qualified_name}` TO `{target.qualified_name}` WRITE_TRUNCATE",
            staging=staging,
        )

    def _replace_partitions(
        self,
        staging: RelationAddress,
        target: RelationAddress,
        *,
        schema: ibis.Schema,
        partition_column: str,
        partition_dates: Sequence[date],
        jobs: LocatedJobs | None = None,
    ) -> str:
        query = date_partition_merge_sql(
            target=target,
            staging=staging,
            columns=schema.names,
            partition_column=partition_column,
            partition_dates=partition_dates,
        )
        return self._mutate(
            jobs,
            "segmentstream_ingestion_partition_",
            lambda **job: self._client.query(query, **_named(job)),
            text=query,
            staging=staging,
        )


def _named(job: dict[str, Any]) -> dict[str, Any]:
    """A query's job naming: an explicit id is never resubmitted under another by the client."""
    return {**job, "job_retry": None} if "job_id" in job else job


def _validate_target_partitioning(
    table: Any,
    *,
    address: RelationAddress,
    partition_column: str | None,
    snapshot: bool = False,
) -> None:
    """Refuses an existing target whose partitioning is not the asset's. A snapshot-history
    target without any snapshot column is a table something else made (a plain table the
    SegmentStream engine published before it stamped snapshot columns, among others), which
    snapshot history never takes over."""
    time_partitioning = getattr(table, "time_partitioning", None)
    if partition_column is None:
        if time_partitioning is not None:
            raise WarehouseMaterializationError(
                f"Warehouse relation {address.qualified_name} is partitioned but the asset is not."
            )
        return
    actual_column = getattr(time_partitioning, "field", None)
    partition_type = str(getattr(time_partitioning, "type_", "")).upper()
    if actual_column != partition_column or partition_type != "DAY":
        if snapshot and not any(
            field.name.casefold() in SNAPSHOT_SCHEMA for field in getattr(table, "schema", ())
        ):
            raise WarehouseMaterializationError(
                f"Warehouse relation {address.qualified_name} has none of the snapshot columns; "
                "snapshot history needs a table it creates itself. Move or drop the existing "
                "table and run the ingestion again."
            )
        raise WarehouseMaterializationError(
            f"Warehouse relation {address.qualified_name} must use native daily DATE "
            f"partitioning on column {partition_column!r}."
        )


def _schema_additions(
    *,
    actual: Sequence[Any],
    expected: Sequence[Any],
    evolution: SchemaEvolution,
    address: RelationAddress,
) -> list[Any]:
    actual_by_name = {field.name: field for field in actual}
    expected_by_name = {field.name: field for field in expected}
    removed = sorted(set(actual_by_name) - set(expected_by_name))
    incompatible = sorted(
        name
        for name in set(actual_by_name) & set(expected_by_name)
        if _field_signature(actual_by_name[name]) != _field_signature(expected_by_name[name])
    )
    additions = [field for field in expected if field.name not in actual_by_name]
    required_additions = [
        field.name for field in additions if field.mode not in {"NULLABLE", "REPEATED"}
    ]
    if removed or incompatible or required_additions:
        raise _schema_mismatch(
            address,
            removed=removed,
            incompatible=incompatible,
            required_additions=required_additions,
        )
    if evolution is SchemaEvolution.FREEZE and additions:
        raise _schema_mismatch(
            address,
            added=[field.name for field in additions],
        )
    return additions


def _schema_mismatch(
    address: RelationAddress,
    *,
    added: Sequence[str] = (),
    removed: Sequence[str] = (),
    incompatible: Sequence[str] = (),
    required_additions: Sequence[str] = (),
) -> WarehouseMaterializationError:
    differences = []
    for label, values in (
        ("added", added),
        ("removed", removed),
        ("changed", incompatible),
        ("new required", required_additions),
    ):
        if values:
            differences.append(f"{label}: {', '.join(values)}")
    return WarehouseMaterializationError(
        f"Ingestion schema for {address.qualified_name} is incompatible ({'; '.join(differences)})."
    )


def _field_signature(field: Any) -> tuple[object, ...]:
    field_type = str(field.field_type).upper()
    field_type = {
        "BOOLEAN": "BOOL",
        "INTEGER": "INT64",
        "FLOAT": "FLOAT64",
        "DECIMAL": "NUMERIC",
        "BIGDECIMAL": "BIGNUMERIC",
    }.get(field_type, field_type)
    precision = getattr(field, "precision", None)
    scale = getattr(field, "scale", None)
    # BigQuery may omit scale=0 for parameterized decimals in API responses.
    if field_type in {"NUMERIC", "BIGNUMERIC"} and precision is not None and scale is None:
        scale = 0
    return (
        field_type,
        str(field.mode).upper(),
        precision,
        scale,
    )


def _bigquery_schema(schema: ibis.Schema) -> list[Any]:
    bq = _bigquery()
    return [
        bq.SchemaField(
            name,
            _bigquery_type(data_type.value_type if isinstance(data_type, dt.Array) else data_type),
            mode=(
                "REPEATED"
                if data_type.is_array()
                else "NULLABLE"
                if data_type.nullable
                else "REQUIRED"
            ),
            **_decimal_parameters(
                data_type.value_type if isinstance(data_type, dt.Array) else data_type
            ),
        )
        for name, data_type in schema.items()
    ]


def _bigquery_type(data_type: dt.DataType) -> str:
    if data_type.is_boolean():
        return "BOOL"
    if data_type.is_integer():
        return "INT64"
    if data_type.is_floating():
        return "FLOAT64"
    if data_type.is_decimal():
        return _bigquery_decimal_type(data_type)
    if data_type.is_string():
        return "STRING"
    if data_type.is_date():
        return "DATE"
    if data_type.is_timestamp():
        return "TIMESTAMP"
    if data_type.is_json():
        return "JSON"
    raise AssertionError(f"Unsupported normalized ingestion type {data_type}.")


def _bigquery_decimal_type(data_type: dt.DataType) -> str:
    precision, scale = _decimal_precision_and_scale(data_type)
    if scale <= 9 and precision <= scale + 29:
        return "NUMERIC"
    if scale <= 38 and precision <= scale + 38:
        return "BIGNUMERIC"
    raise WarehouseMaterializationError(
        f"BigQuery cannot represent ingestion decimal({precision}, {scale})."
    )


def _decimal_parameters(data_type: dt.DataType) -> dict[str, int]:
    if not data_type.is_decimal():
        return {}
    precision, scale = _decimal_precision_and_scale(data_type)
    return {"precision": precision, "scale": scale}


def _decimal_precision_and_scale(data_type: dt.DataType) -> tuple[int, int]:
    precision = data_type.precision
    scale = data_type.scale
    if not isinstance(precision, int) or not isinstance(scale, int):
        raise AssertionError("Normalized decimal types always have precision and scale.")
    return precision, scale


def _attempt_digest(address: RelationAddress, key: str) -> str:
    """What names an attempt's staging table and load jobs: its key and its target."""
    return hashlib.sha256(f"{key}\n{address.qualified_name}".encode()).hexdigest()[:32]


def _quoted_relation(address: RelationAddress) -> str:
    return f"`{address.qualified_name}`"


def _quoted_identifier(value: str) -> str:
    return f"`{value.replace('`', r'\`')}`"


def _bigquery() -> Any:
    try:
        from google.cloud import bigquery
    except ImportError as error:
        raise WarehouseMaterializationError(
            "BigQuery ingestion requires segmentstream-pipeline[bigquery]."
        ) from error
    return bigquery


def _job_id(job: Any) -> str:
    value = getattr(job, "job_id", None)
    if not isinstance(value, str) or not value:
        raise WarehouseMaterializationError("BigQuery did not return an ingestion job ID.")
    return value


__all__ = ["STAGING_LIFETIME", "BigQueryIngestionAdapter"]
