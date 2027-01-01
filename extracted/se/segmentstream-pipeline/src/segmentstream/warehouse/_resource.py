import base64
import hashlib
import logging
import re
import weakref
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager, nullcontext
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import dagster as dg
import ibis
import ibis.expr.types as ir
from pydantic import Field, PrivateAttr

from segmentstream import _deadline
from segmentstream._ingestion import IngestionResource
from segmentstream._ingestion._spool import (
    DEFAULT_FILE_MAX_BYTES,
    schema_fingerprint,
    spool_resource,
)
from segmentstream.warehouse._bigquery_ingestion import BigQueryIngestionAdapter
from segmentstream.warehouse._bigquery_partition_merge import (
    _quoted_identifier,
    date_partition_merge_sql,
)
from segmentstream.warehouse._configuration import (
    WarehouseRuntimeConfiguration,
    require_warehouse_identifier,
)
from segmentstream.warehouse._errors import (
    TransientWarehouseError,
    WarehouseConnectionError,
    WarehouseMaterializationError,
    materialization_error,
)
from segmentstream.warehouse._ingestion import IngestionResult, WarehouseIngestionAdapter
from segmentstream.warehouse._ingestion_legs import IngestionLeg
from segmentstream.warehouse._journal import (
    COMMIT,
    PROBE,
    QUERY,
    RELEASE,
    SCRATCH,
    STAGING,
    JobRef,
    Journal,
    bind,
    bound,
    decode_scalar,
    encode_scalar,
    execute_result,
    reread,
    schema_digest,
)
from segmentstream.warehouse._leg import CLEANUP_SECONDS, bound_requests, send_within
from segmentstream.warehouse._partitions import (
    filter_date_partitions,
    normalize_partition_dates,
)
from segmentstream.warehouse._publication import (
    LocatedJobs,
    PublicationJobs,
    PublicationRefused,
    await_prior,
    resolve_location,
    submit,
)
from segmentstream.warehouse._relations import RelationAddress


class WarehouseResource(dg.ConfigurableResource):
    """A lazily connected Ibis warehouse resource.

    All fields are optional so Dagster can inspect definitions without runtime
    environment variables. Missing values are resolved only when a method first
    accesses the warehouse.

    The SegmentStream engine binds a step's :class:`Journal` around its function call and write
    (:meth:`journaled`). Bound, every BigQuery job the step makes through the resource (scratch
    tables, their release, queries, a write's staging table and commits) is a numbered call of
    the journal, so the step can be called again in a later leg of its attempt and find them
    (see :mod:`._journal`). Unbound, every method behaves as it always has.
    """

    engine: str | None = None
    catalog: str | None = None
    default_namespace: str | None = None
    location: str | None = None
    ingestion_file_max_bytes: int = Field(default=DEFAULT_FILE_MAX_BYTES, gt=0)

    _backend: Any = PrivateAttr(default=None)
    _qualified_inputs: bool = PrivateAttr(default=False)
    _ensured_namespaces: set[str] = PrivateAttr(default_factory=set)
    _resolved_configuration: WarehouseRuntimeConfiguration | None = PrivateAttr(default=None)
    _scratch_tables: dict[str, RelationAddress] = PrivateAttr(default_factory=dict)
    #: Under a journal, the in-memory table of each content digest (see _stable_memtables).
    _memtables: dict[bytes, Any] = PrivateAttr(default_factory=dict)
    #: The content-named in-memory tables each leg's journal has uploaded (see _uploaded_sql).
    _leg_uploads: weakref.WeakKeyDictionary[Journal, set[str]] = PrivateAttr(
        default_factory=weakref.WeakKeyDictionary
    )

    @property
    def configuration(self) -> WarehouseRuntimeConfiguration:
        if self._resolved_configuration is None:
            self._resolved_configuration = WarehouseRuntimeConfiguration.resolve(
                engine=self.engine,
                catalog=self.catalog,
                default_namespace=self.default_namespace,
                location=self.location,
            )
        return self._resolved_configuration

    @property
    def backend(self) -> Any:
        if self._backend is None:
            configuration = self.configuration
            try:
                self._backend = _connect_bigquery(configuration)
            except Exception as error:
                raise WarehouseConnectionError(
                    "Could not connect to the workspace data warehouse."
                ) from error
        return self._backend

    def address(self, *, name: str, namespace: str | None = None) -> RelationAddress:
        configuration = self.configuration
        return RelationAddress(
            catalog=configuration.catalog,
            namespace=namespace or configuration.default_namespace,
            name=name,
        )

    def table(self, *, name: str, namespace: str | None = None) -> ir.Table:
        """The warehouse table ``name``, as Ibis loads it.

        Under a bound journal the lookup is a call of the step's journal: a lookup that failed
        fails the same in every later leg, so a function that caught it goes the way it went.
        A lookup that succeeded is made again in a later leg, which must find the columns the
        first one found: the answers of the step's finished queries were read under them. One
        that fails only then, or finds other columns, fails the attempt, retryably.
        """
        address = self.address(name=name, namespace=namespace)
        journal = self._open_journal()
        if journal is None:
            return self._load_table(address)

        def look_up() -> tuple[str, ir.Table]:
            table = self._load_table(address)
            return schema_digest(table.schema()), table

        with journal.invocation(PROBE):
            return journal.repeated(
                PROBE,
                f"table {address.qualified_name}",
                look_up,
                lambda: TransientWarehouseError(
                    f"Warehouse relation {address.qualified_name} changed its columns while "
                    "the step ran: a later leg found others than the leg that began it. "
                    "A retry of the attempt starts from the columns it has now."
                ),
            )

    def _load_table(self, address: RelationAddress) -> ir.Table:
        try:
            table = self.backend.table(
                address.name,
                database=(address.catalog, address.namespace)
                if self._qualified_inputs
                else address.namespace,
            )
        except Exception as error:
            raise materialization_error(
                f"Could not load warehouse relation {address.qualified_name}.", error
            ) from error
        if not isinstance(table, ir.Table):
            raise WarehouseMaterializationError(
                f"Warehouse relation {address.qualified_name} is not a table expression."
            )
        return table

    def ensure_namespace(self, namespace: str) -> None:
        configuration = self.configuration
        namespace = require_warehouse_identifier(
            namespace,
            description="namespace",
        )
        if namespace in self._ensured_namespaces:
            return
        options = {"location": configuration.location} if configuration.location is not None else {}
        try:
            self.backend.create_database(
                namespace,
                catalog=configuration.catalog,
                force=True,
                **options,
            )
        except Exception as error:
            raise materialization_error(
                f"Could not create warehouse namespace {configuration.catalog}.{namespace}.", error
            ) from error
        self._ensured_namespaces.add(namespace)

    def replace_table(
        self,
        *,
        address: RelationAddress,
        expression: ir.Table,
        partition_column: str | None = None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
    ) -> ir.Table:
        """Atomically replace all rows, optionally preserving a physical daily DATE layout.

        ``publishing``, when given, is entered around the replacement and held until it ends;
        an error it raises on entry stops the replacement before the target changes. When it
        yields the publication's jobs, the replacement is one query job under the publication's
        id, submitted once every older publisher's job has ended (see :mod:`._publication`).
        Under a bound journal the replacement is always such a job (under the journal's own id
        when there is no publication) and a call of the journal.
        """
        if address.catalog != self.configuration.catalog:
            raise WarehouseMaterializationError(
                "Warehouse assets cannot be materialized outside the workspace catalog."
            )
        if not isinstance(expression, ir.Table):
            raise WarehouseMaterializationError(
                "Warehouse-backed assets must return an Ibis table expression."
            )
        if partition_column is not None:
            require_warehouse_identifier(partition_column, description="storage partition column")
            # Reuse the DATE contract without applying any execution-date filter.
            filter_date_partitions(expression, column=partition_column, partition_dates=())
        journal = self._open_journal()
        self.ensure_namespace(address.namespace)
        try:
            with publishing() if publishing is not None else nullcontext() as jobs:
                if journal is not None:
                    self._journaled_replace(journal, jobs, address, expression, partition_column)
                    table = self._target(address)
                elif jobs is not None:
                    located = self._located(jobs, address)
                    await_prior(self.backend.client, jobs)
                    self._commit(
                        located, _create_sql(self.backend, address, expression, partition_column)
                    )
                    table = self._target(address)
                else:
                    table = self.backend.create_table(
                        address.name,
                        obj=expression,
                        database=address.namespace,
                        overwrite=True,
                        **(
                            {"partition_by": [partition_column]}
                            if partition_column is not None
                            else {}
                        ),
                    )
        except (WarehouseMaterializationError, PublicationRefused):
            raise
        except Exception as error:
            raise materialization_error(
                f"Could not materialize warehouse relation {address.qualified_name}.", error
            ) from error
        if not isinstance(table, ir.Table):
            raise WarehouseMaterializationError(
                f"Warehouse relation {address.qualified_name} was not materialized as a table."
            )
        return table

    def ingest_resource(
        self,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
    ) -> IngestionResult:
        """Stream a resource through local NDJSON files into the configured warehouse.

        ``publishing``, when given, is entered around the writes to the target table, once the
        rows are staged and validated, and held until they finish; an error it raises on entry
        stops the ingestion before the target changes.
        """

        if address.catalog != self.configuration.catalog:
            raise WarehouseMaterializationError(
                "Warehouse assets cannot be materialized outside the workspace catalog."
            )
        if (partition_column is None) != (partition_dates is None):
            raise WarehouseMaterializationError(
                "A partitioned ingestion requires both a date column and selected dates."
            )
        if partition_dates is not None:
            partition_dates = normalize_partition_dates(partition_dates)
            if not partition_dates:
                return IngestionResult(
                    row_count=0,
                    byte_count=0,
                    file_count=0,
                    schema_fingerprint=schema_fingerprint(resource.schema),
                    load_job_ids=(),
                )
        with TemporaryDirectory(prefix="segmentstream-ingestion-") as directory:
            package = spool_resource(
                resource,
                directory=Path(directory) / "spool",
                file_max_bytes=self.ingestion_file_max_bytes,
            )
            self.ensure_namespace(address.namespace)
            configuration = self.configuration
            if configuration.engine != "bigquery":
                raise AssertionError("Warehouse configuration admitted an unsupported engine.")
            adapter: WarehouseIngestionAdapter = BigQueryIngestionAdapter(
                backend=self.backend,
                location=configuration.location,
            )
            return adapter.ingest(
                address=address,
                resource=resource,
                package=package,
                partition_column=partition_column,
                partition_dates=partition_dates,
                publishing=publishing,
            )

    def ingestion_leg(
        self,
        *,
        address: RelationAddress,
        key: str,
        leg: int,
        carried: object,
        run_id: str,
        asset_key: str,
        partition_column: str | None = None,
        partition_dates: Sequence[date] | None = None,
    ) -> IngestionLeg:
        """One leg of a row ingestion whose calls and legs stage into one table per attempt.

        ``key`` names the attempt (its caller derives it from run, step and attempt), ``leg``
        counts from 1, and ``carried`` is the state the previous leg's :meth:`IngestionLeg.end_leg`
        returned, ``None`` for the first. ``run_id`` and ``asset_key`` identify a snapshot. See
        :mod:`._ingestion_legs`; :meth:`ingest_resource` is the ingestion of one call.
        """
        if address.catalog != self.configuration.catalog:
            raise WarehouseMaterializationError(
                "Warehouse assets cannot be materialized outside the workspace catalog."
            )
        if (partition_column is None) != (partition_dates is None):
            raise WarehouseMaterializationError(
                "A partitioned ingestion requires both a date column and selected dates."
            )
        if partition_dates is not None:
            partition_dates = normalize_partition_dates(partition_dates)
            if not partition_dates:
                raise WarehouseMaterializationError(
                    "A partitioned ingestion leg needs at least one selected date."
                )
        configuration = self.configuration
        if configuration.engine != "bigquery":
            raise AssertionError("Warehouse configuration admitted an unsupported engine.")
        if carried is None:
            self.ensure_namespace(address.namespace)
        return IngestionLeg(
            # A journal bound around the leg's final phase makes its validations and publish
            # calls of it (see _bigquery_ingestion); its calls' loads never are.
            BigQueryIngestionAdapter(
                backend=self.backend, location=configuration.location, journal=self._open_journal
            ),
            address=address,
            key=key,
            leg=leg,
            carried=carried,
            run_id=run_id,
            asset_key=asset_key,
            partition_column=partition_column,
            partition_dates=partition_dates,
            file_max_bytes=self.ingestion_file_max_bytes,
        )

    def replace_date_partitions(
        self,
        *,
        address: RelationAddress,
        expression: ir.Table,
        partition_column: str,
        partition_dates: Sequence[date],
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
    ) -> ir.Table:
        """Atomically replace exactly the selected dates in a daily-partitioned table.

        With ``publishing``, the dates are computed into a staging table first, and the context
        is entered only around the commit that follows: the target's creation from the staged
        dates, or their merge into it, held until it ends. An error it raises on entry stops the
        write before the target changes. When it yields the publication's jobs, that commit is
        a query job under the publication's id, submitted once every older publisher's job has
        ended (see :mod:`._publication`). Under a bound journal the dates are always staged
        first, with or without a publication, and the staging, the reads of the target's
        metadata and the commits are calls of the journal; the staging table is dropped by the
        step's finish (:meth:`finish_journal`), not here, since a later leg may still need it.
        """

        if address.catalog != self.configuration.catalog:
            raise WarehouseMaterializationError(
                "Warehouse assets cannot be materialized outside the workspace catalog."
            )
        if not isinstance(expression, ir.Table):
            raise WarehouseMaterializationError(
                "Warehouse-backed assets must return an Ibis table expression."
            )
        partition_dates = normalize_partition_dates(partition_dates)
        filtered = filter_date_partitions(
            expression,
            column=partition_column,
            partition_dates=partition_dates,
        )
        if not partition_dates:
            return filtered
        journal = self._open_journal()
        self.ensure_namespace(address.namespace)
        try:
            if publishing is not None or journal is not None:
                table = self._publish_date_partitions(
                    address,
                    filtered,
                    partition_column,
                    partition_dates,
                    publishing or _without_publication,
                    journal,
                )
            else:
                table = self._write_date_partitions(
                    address, filtered, partition_column, partition_dates
                )
        except (WarehouseMaterializationError, PublicationRefused):
            raise
        except Exception as error:
            raise materialization_error(
                f"Could not materialize warehouse date partitions in {address.qualified_name}.",
                error,
            ) from error
        if not isinstance(table, ir.Table):
            raise WarehouseMaterializationError(
                f"Warehouse relation {address.qualified_name} was not materialized as a table."
            )
        return table

    def _write_date_partitions(
        self,
        address: RelationAddress,
        filtered: ir.Table,
        partition_column: str,
        partition_dates: Sequence[date],
    ) -> ir.Table | None:
        """Creates the target with the dates, or merges them into it if it exists by then."""
        table: ir.Table | None = None
        table_metadata = _get_bigquery_table(self.backend, address)
        if table_metadata is None:
            table = self._create_date_partitioned_table(
                address=address,
                expression=filtered,
                partition_column=partition_column,
            )
            if table is None:
                table_metadata = _get_bigquery_table(self.backend, address)
        if table_metadata is not None:
            _validate_bigquery_date_partition(
                table_metadata,
                address=address,
                partition_column=partition_column,
            )
            self._replace_existing_date_partitions(
                address=address,
                expression=filtered,
                partition_column=partition_column,
                partition_dates=partition_dates,
            )
            table = self._target(address)
        return table

    def _publish_date_partitions(
        self,
        address: RelationAddress,
        filtered: ir.Table,
        partition_column: str,
        partition_dates: Sequence[date],
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]],
        journal: Journal | None = None,
    ) -> ir.Table:
        """Stages the dates, then, inside the publication, creates the target from them or
        merges them into it.

        The computation runs before the publication is entered, so a wide fan-out computes its
        steps in parallel and holds the publication (and its table's seat) for the commit alone.
        The staging table expires on its own should its worker stop before dropping it, or fail
        to (see :func:`_drop_staging`).
        """
        staging = self._stage(address, filtered, journal)
        try:
            with publishing() as jobs:
                located: LocatedJobs | None = None
                if jobs is not None:
                    located = self._located(jobs, address)
                    await_prior(self.backend.client, jobs, journal.wait if journal else None)
                table_metadata = self._probe(address, journal)
                if table_metadata is None:
                    if self._create_from_staging(
                        address, staging, filtered.columns, partition_column, located, journal
                    ):
                        return self._target(address)
                    table_metadata = self._probe(address, journal)
                _validate_bigquery_date_partition(
                    table_metadata,
                    address=address,
                    partition_column=partition_column,
                )
                self._mutate(
                    located,
                    date_partition_merge_sql(
                        target=address,
                        staging=staging,
                        columns=filtered.columns,
                        partition_column=partition_column,
                        partition_dates=partition_dates,
                    ),
                    address,
                    journal,
                )
                return self._target(address)
        finally:
            if journal is None:
                _drop_staging(self.backend, staging)

    def _stage(
        self, address: RelationAddress, filtered: ir.Table, journal: Journal | None
    ) -> RelationAddress:
        """Computes the dates into a staging table beside the target, expiring after a day."""
        if journal is None:
            staging = _staging_address(address)
            self.backend.create_table(
                staging.name,
                obj=filtered,
                database=staging.namespace,
                overwrite=False,
                options={"expiration_timestamp": _staging_expiration()},
            )
            return staging
        staging = _staging_address(address, journal.table_suffix(journal.position))
        backend = self.backend
        filtered = self._stable_memtables(filtered)
        journal.call_job(
            backend.client,
            STAGING,
            f"{address.qualified_name}\n{_stable_sql(backend, filtered)}",
            statement=lambda: _create_table_sql(
                staging, self._uploaded_sql(journal, filtered), _staging_expiration()
            ),
            location=lambda: self._journal_location(journal, staging.namespace),
            complete=_nothing,
            answer=_no_answer,
            target=(staging.namespace, staging.name),
        )
        return staging

    def _probe(self, address: RelationAddress, journal: Journal | None) -> Any | None:
        """The target's metadata, or None when it does not exist.

        Under a journal it is a call: what decides between creating the target and merging into
        it is read once, so a later leg takes the branch this one took.
        """
        if journal is None:
            return _get_bigquery_table(self.backend, address)
        recorded = journal.remember(
            PROBE,
            address.qualified_name,
            lambda: _partitioning(_get_bigquery_table(self.backend, address)),
        )
        return _partitioned(recorded)

    def _create_from_staging(
        self,
        address: RelationAddress,
        staging: RelationAddress,
        columns: Sequence[str],
        partition_column: str,
        jobs: LocatedJobs | None,
        journal: Journal | None = None,
    ) -> bool:
        """Creates the target as a copy of the staged dates; False when another writer did."""
        names = ", ".join(_quoted_identifier(column) for column in columns)
        try:
            self._mutate(
                jobs,
                f"CREATE TABLE `{address.qualified_name}` PARTITION BY "
                f"{_quoted_identifier(partition_column)} AS SELECT {names} "
                f"FROM `{staging.qualified_name}`",
                address,
                journal,
            )
        except Exception as error:
            # Another partition may have created the target after our metadata read. Its rows
            # do not include this worker's partition; still perform our write.
            if getattr(error, "code", None) != 409 or self._probe(address, journal) is None:
                raise
            return False
        return True

    def _create_date_partitioned_table(
        self,
        *,
        address: RelationAddress,
        expression: ir.Table,
        partition_column: str,
    ) -> ir.Table | None:
        try:
            return self.backend.create_table(
                address.name,
                obj=expression,
                database=address.namespace,
                overwrite=False,
                partition_by=[partition_column],
            )
        except Exception as error:
            # Another partition may have created the target after our metadata read.
            # Its rows do not include this worker's partition; still perform our write.
            if getattr(error, "code", None) != 409:
                raise
            if _get_bigquery_table(self.backend, address) is None:
                raise
            return None

    def table_date_partitions(
        self,
        *,
        name: str,
        namespace: str | None,
        partition_column: str,
        partition_dates: Sequence[date],
    ) -> ir.Table:
        table = self.table(name=name, namespace=namespace)
        journal = self._open_journal()
        if journal is None:
            return filter_date_partitions(
                table, column=partition_column, partition_dates=partition_dates
            )
        # The filter is part of what the function asked for, and a call of its own after the
        # lookup's: its failure is recorded and raised again in later legs, and its success
        # takes its place in the journal too, so no later leg takes another call's entry for it.
        dates = " ".join(str(day) for day in partition_dates)
        with journal.invocation(PROBE):
            return journal.repeated(
                PROBE,
                f"partitions {name} {namespace} {partition_column} {dates}",
                lambda: (
                    None,
                    filter_date_partitions(
                        table, column=partition_column, partition_dates=partition_dates
                    ),
                ),
                lambda: WarehouseMaterializationError(
                    "A partition filter has no outcome to change."
                ),
            )

    def _replace_existing_date_partitions(
        self,
        *,
        address: RelationAddress,
        expression: ir.Table,
        partition_column: str,
        partition_dates: Sequence[date],
    ) -> None:
        staging = _staging_address(address)
        self.backend.create_table(
            staging.name,
            obj=expression,
            database=address.namespace,
            overwrite=False,
            options={"expiration_timestamp": _staging_expiration()},
        )
        try:
            merge = date_partition_merge_sql(
                target=address,
                staging=staging,
                columns=expression.columns,
                partition_column=partition_column,
                partition_dates=partition_dates,
            )
            self.backend.raw_sql(merge)
        finally:
            _drop_staging(self.backend, staging)

    def _located(self, jobs: PublicationJobs, address: RelationAddress) -> LocatedJobs:
        """The publication's jobs in the one location the target's jobs run in."""
        location = resolve_location(
            self.backend.client, self.configuration.location, address.catalog, address.namespace
        )
        return LocatedJobs(jobs, location)

    def _mutate(
        self,
        jobs: LocatedJobs | None,
        sql: str,
        address: RelationAddress,
        journal: Journal | None = None,
    ) -> None:
        """Runs one query that mutates a target: under a journal as its call; else under the
        publication's next job id when it names its jobs, else as any query."""
        if journal is not None:
            self._journaled_commit(journal, jobs, sql, address)
        elif jobs is not None:
            self._commit(jobs, sql)
        else:
            self.backend.raw_sql(sql)

    def _commit(self, jobs: LocatedJobs, sql: str) -> None:
        """Runs one query that mutates a target, under the publication's next job id."""
        client = self.backend.client
        location = jobs.location
        submit(
            client,
            jobs,
            lambda job_id: client.query(sql, location=location, job_id=job_id, job_retry=None),
        )

    def _target(self, address: RelationAddress) -> ir.Table:
        return self.backend.table(
            address.name,
            database=(address.catalog, address.namespace)
            if self._qualified_inputs
            else address.namespace,
        )

    def materialize_scratch(self, expression: ir.Table) -> ir.Table:
        """Freeze an intermediate result until asset output publication and resource teardown.

        Under a bound journal the table is named from the step's attempt and the call's number,
        and dropped by the step's finish (:meth:`finish_journal`) rather than the teardown.
        """
        from segmentstream.authoring._execution import validate_sql_table

        journal = self._open_journal()
        if journal is not None:
            # The validation compiles the expression, so it is part of the call a later leg
            # must see fail the same way.
            with journal.invocation(SCRATCH):
                validate_sql_table(expression, asset="warehouse scratch")
                return self._journaled_scratch(journal, expression)
        validate_sql_table(expression, asset="warehouse scratch")
        address = self.address(name=f"_segmentstream_scratch_{uuid4().hex}")
        # Track before creation so partially successful requests are also cleaned up.
        self._scratch_tables[address.name] = address
        self.ensure_namespace(address.namespace)
        try:
            result = self.backend.create_table(
                address.name,
                obj=expression,
                database=address.namespace,
                overwrite=False,
                # Normal teardown drops these immediately; expiration also covers
                # a worker being killed before its teardown can execute.
                options={"expiration_timestamp": datetime.now(UTC) + _SCRATCH_LIFETIME},
            )
        except Exception as error:
            raise materialization_error(
                "Could not materialize warehouse scratch.", error
            ) from error
        if not isinstance(result, ir.Table):
            raise WarehouseMaterializationError("Scratch materialization did not return a table.")
        return result

    def release_scratch(self, table: ir.Table) -> None:
        """Release a consumed intermediate without allowing arbitrary table deletion."""
        name = table.op().name
        journal = self._open_journal()
        if journal is not None:
            with journal.invocation(RELEASE):
                self._journaled_release(journal, name)
            return
        address = self._scratch_tables.get(name)
        if address is None:
            raise WarehouseMaterializationError("Only owned scratch tables can be released.")
        self.backend.drop_table(address.name, database=address.namespace, force=True)
        del self._scratch_tables[name]

    def iterate(
        self,
        initial: ir.Table,
        *,
        step: Callable[[ir.Table], ir.Table],
        changed: Callable[[ir.Table, ir.Table], ir.BooleanScalar],
        max_iterations: int = 1000,
    ) -> ir.Table:
        """Resolve a fixed point with SQL transformations and a scalar convergence check."""
        from segmentstream.warehouse._iteration import iterate

        return iterate(self, initial, step=step, changed=changed, max_iterations=max_iterations)

    def execute(self, expression: ir.Expr, *, limit: int | None = None) -> Any:
        """The expression's value, as Ibis executes it.

        Under a bound journal the query is a call of the step's journal and returns the same
        value; replayed, a scalar comes from the journal and a larger result is read again from
        the finished job.
        """
        if limit is not None and limit < 1:
            raise ValueError("Warehouse execution limit must be positive.")
        journal = self._open_journal()
        if journal is not None:
            with journal.invocation(QUERY):
                return self._journaled_execute(journal, expression, limit)
        try:
            from ibis.expr import operations as ops

            # Ibis overwrites the result names before conversion. For raw SQL keep them
            # until the same order check as a journaled query, using the one query's rows.
            if isinstance(expression, ir.Table) and isinstance(expression.op(), ops.SQLQueryResult):
                backend = self.backend
                rows = backend.raw_sql(_prepared_sql(backend, expression, limit))
                arrow = rows.to_arrow(
                    progress_bar_type=None, bqstorage_client=backend.storage_client
                )
                return execute_result(expression, arrow)
            return self.backend.execute(expression, limit=limit)
        except WarehouseMaterializationError:
            raise
        except Exception as error:
            raise materialization_error("Warehouse query execution failed.", error) from error

    # ---- a step's journal (the SegmentStream engine's) --------------------------------------

    @contextmanager
    def journaled(self, journal: Journal) -> Iterator[Journal]:
        """Binds ``journal`` to this resource for the calling thread, around one step's function
        call and write.

        Bind on the thread that calls the function. Steps on other threads are not affected,
        each with its own binding or none, and a journaled call that reaches the resource from
        another thread through a copied context is refused. The binding ends with the block,
        however it ends, a :class:`LegEnded` included.
        """
        with bind(self, journal):
            yield journal

    def finish_journal(self, journal: Journal) -> None:
        """Drops the scratch and staging tables the step's calls made and did not release.

        The engine calls it once, when the step has finished, successfully or not, and never
        after a leg its budget ended (the next leg still needs them). The drops keep to one
        deadline on the worker's own clock: :data:`CLEANUP_SECONDS` from now, and never past
        what the leg's invocation affords before its outcome is recorded (see
        :func:`_cleanup_deadline`), each request without the client's own retry, given what is
        left of the deadline once any refresh of credentials before it is done, and tried again
        after a transient failure while time is left (:func:`send_within`). A table that cannot
        be dropped in that time is logged and left to its expiry, which also covers an attempt
        that never gets here. It never raises for a drop.
        """
        leftovers = journal.finish()
        if not leftovers:
            return
        logger = logging.getLogger(__name__)
        try:
            client = self.backend.client
        except Exception:
            logger.exception("Could not connect to drop a finished step's warehouse tables")
            return
        deadline = _cleanup_deadline(journal)
        catalog = self.configuration.catalog

        def dropping(table: str) -> Callable[[float], None]:
            return lambda left: client.delete_table(
                table, not_found_ok=True, retry=None, timeout=left
            )

        for namespace, name in leftovers:
            try:
                send_within(
                    deadline,
                    dropping(f"{catalog}.{namespace}.{name}"),
                    what=f"drop warehouse table {namespace}.{name}",
                )
            except Exception:
                logger.exception(
                    "Could not drop warehouse table %s.%s of a finished step; "
                    "it expires on its own",
                    namespace,
                    name,
                )

    def cancel_journaled_job(self, journal: Journal) -> bool:
        """Asks BigQuery to cancel the job the journal says is running, and reports whether that
        job is known to have ended.

        The engine calls it when an attempt ends with the job still running: between legs of a
        run being cancelled, and when the attempt fails. Cancelling is best effort and BigQuery
        stops a job a moment after it is asked, so the worker asks, then looks the job up until
        BigQuery says it is done. One deadline on the worker's own clock bounds all of it, the
        request, every lookup, every retry of each and every refresh of credentials inside
        them: :data:`CANCEL_WAIT_SECONDS` from now, and never past what the invocation can still
        afford before the outcome is recorded (see :meth:`LegBudget.closing`). Each try of a
        request goes without the client's own retries, whose deadline is ten minutes, its
        transport timeout what is left of the deadline once any refresh of credentials before it
        is done, and a transient failure is tried again, after a pause, while time is left
        (:func:`send_within`). True only when BigQuery says
        the job is done (or nothing was running); False when the deadline passed first, as when
        BigQuery cannot be reached at all, or a lookup failed for good: the job is taken as
        still running.
        """
        running = journal.running
        if running is None:
            return True
        logger = logging.getLogger(__name__)
        try:
            client = self.backend.client
        except Exception:
            logger.exception("Could not connect to cancel warehouse job %s", running.job_id)
            return False
        job_id, location = running.job_id, running.location
        deadline = _work_of(journal).ending(CANCEL_WAIT_SECONDS)
        # One pacing for the whole cancel: its retries and its lookups' pauses grow together.
        pacing = _deadline.Pacing(
            deadline, first=_CANCEL_POLL_SECONDS, most=_CANCEL_POLL_MAX_SECONDS
        )
        job: Any = None
        try:
            job = send_within(
                deadline,
                lambda left: client.cancel_job(job_id, location=location, retry=None, timeout=left),
                what=f"ask BigQuery to cancel warehouse job {job_id}",
                pacing=pacing,
            )
        except Exception:
            logger.exception("Could not ask BigQuery to cancel warehouse job %s", job_id)
        for _ in range(_CANCEL_LOOKUPS):
            if getattr(job, "state", None) == "DONE" or deadline.passed:
                break
            # BigQuery stops a cancelled job a moment later: look it up again after a pause.
            if job is not None and not pacing.pause():
                break
            try:
                job = send_within(
                    deadline,
                    lambda left: client.get_job(
                        job_id, location=location, retry=None, timeout=left
                    ),
                    what=f"look up warehouse job {job_id}",
                    pacing=pacing,
                )
            except TimeoutError:
                break
            except Exception:
                logger.exception("Could not look up warehouse job %s", job_id)
                return False
        return getattr(job, "state", None) == "DONE"

    def extend_journal_tables(self, journal: Journal) -> None:
        """Pushes the expiry of every table the journal still needs, at a leg's end.

        A staging table then expires a day after the last leg that needed it, a scratch table
        seven days after, as each did from its creation: a step whose waits span days keeps
        them for as long as its legs go on. Best effort, and bounded as :meth:`finish_journal`'s
        drops are: a table whose expiry cannot be pushed in that time is logged, and a later leg
        that misses it fails as for any missing table.
        """
        tables = journal.tables()
        if not tables:
            return
        logger = logging.getLogger(__name__)
        try:
            client = self.backend.client
        except Exception:
            logger.exception("Could not connect to extend a step's warehouse tables")
            return
        bq = _bigquery()
        now = datetime.now(UTC)
        deadline = _cleanup_deadline(journal)

        def extending(table: Any) -> Callable[[float], Any]:
            return lambda left: client.update_table(table, ["expires"], retry=None, timeout=left)

        for kind, namespace, name in tables:
            table = bq.Table(f"{self.configuration.catalog}.{namespace}.{name}")
            table.expires = now + (_STAGING_LIFETIME if kind == STAGING else _SCRATCH_LIFETIME)
            try:
                send_within(
                    deadline,
                    extending(table),
                    what=f"extend warehouse table {namespace}.{name}",
                )
            except Exception:
                logger.exception(
                    "Could not extend warehouse table %s.%s of a step that goes on",
                    namespace,
                    name,
                )

    def _stable_memtables(self, expression: Any) -> Any:
        """``expression`` with every in-memory table Ibis named at random named after its
        content instead, so a replayed call that builds the same data asks for the same query.

        One table of each content is kept, so a function that builds it again asks for the same
        table; a journaled call uploads it as :meth:`_uploaded_sql` says.
        """
        from ibis.expr import operations as ops

        replacements: dict[Any, Any] = {}
        for node in expression.op().find(ops.InMemoryTable):
            unnamed = _RANDOM_MEMTABLE.fullmatch(node.name)
            if unnamed is None:
                continue
            digest = _content_digest(node)
            stable = self._memtables.get(digest)
            if stable is None:
                name = unnamed[1] + base64.b32encode(digest[:16]).decode().rstrip("=").lower()
                stable = ops.InMemoryTable(name=name, schema=node.schema, data=node.data)
                self._memtables[digest] = stable
            replacements[node] = stable
        if not replacements:
            return expression
        return expression.op().replace(replacements).to_expr()

    def _uploaded_sql(self, journal: Journal, expression: ir.Expr, limit: int | None = None) -> str:
        """The SQL a journaled call submits for ``expression``, with the content-named in-memory
        tables it reads uploaded first.

        Ibis uploads an in-memory table into the identity's session dataset with
        ``WRITE_EMPTY``, and that dataset outlives the connection: its tables stay until
        BigQuery expires them, about a day later. Under a journal a table's name is its content
        (see :meth:`_stable_memtables`), so a table BigQuery refuses to upload because the name
        holds rows already (an earlier leg, another run or a step beside this one uploaded it)
        holds this content, and is used as it is. Nothing says such a table outlives this leg,
        though (an earlier run's may be about to expire), so its expiry is pushed a day ahead,
        as a staging table's is; one that turns out to have expired already is uploaded again.
        Each leg uploads what its calls submit once, and does not trust an upload an earlier leg
        made on the same connection, which may have expired since. Nothing deletes these tables
        at the process's exit, as Ibis does its own: another step may be reading one; BigQuery
        expires them.
        """
        backend = self.backend
        upload = getattr(backend, "_register_in_memory_table", None)
        registered = getattr(backend, "_memtables", None)
        if upload is not None and registered is not None:
            from ibis.expr import operations as ops

            named = {node.name for node in self._memtables.values()}
            uploaded = self._leg_uploads.setdefault(journal, set())
            for node in expression.op().find(ops.InMemoryTable):
                if node.name not in named:
                    continue
                if node.name not in uploaded:
                    _upload_memtable(backend, upload, node)
                    uploaded.add(node.name)
                # Ibis's own pre-execute hook then leaves it alone.
                registered.add(node)
        return _prepared_sql(backend, expression, limit)

    def _open_journal(self) -> Journal | None:
        """The journal bound to this resource here, checked open; None when none is bound."""
        journal = bound(self)
        if journal is not None:
            journal.ensure_open()
        return journal

    def _journal_location(self, journal: Journal, namespace: str) -> str | None:
        """Where the journal's own jobs run: the configured location, else the dataset's."""
        return journal.location(
            lambda: resolve_location(
                self.backend.client,
                self.configuration.location,
                self.configuration.catalog,
                namespace,
            )
        )

    def _query_location(self, journal: Journal) -> str | None:
        """Where a journaled query that writes nothing runs: the journal's location, else the
        configured one, else the default dataset's. With none of them (no location configured
        and no default dataset, which an unjournaled query does not need either) BigQuery
        chooses, as it does for Ibis, and the journal keeps its choice for the attempt."""
        from google.api_core.exceptions import NotFound

        def resolve() -> str | None:
            try:
                return resolve_location(
                    self.backend.client,
                    self.configuration.location,
                    self.configuration.catalog,
                    self.configuration.default_namespace,
                )
            except NotFound:
                return None

        return journal.location(resolve)

    def _journaled_replace(
        self,
        journal: Journal,
        jobs: PublicationJobs | None,
        address: RelationAddress,
        expression: ir.Table,
        partition_column: str | None,
    ) -> None:
        located = self._located(jobs, address) if jobs is not None else None
        if jobs is not None:
            await_prior(self.backend.client, jobs, journal.wait)
        backend = self.backend
        expression = self._stable_memtables(expression)
        # Fingerprinted without the session Ibis qualifies in-memory tables with, which differs
        # between legs; prepared (its in-memory tables uploaded) only when it is submitted.
        partition = f" PARTITION BY `{partition_column}`" if partition_column is not None else ""
        self._journaled_commit(
            journal,
            located,
            f"CREATE OR REPLACE TABLE `{address.qualified_name}`{partition} AS "
            f"{_stable_sql(backend, expression)}",
            address,
            statement=lambda: _replacement_sql(
                address, self._uploaded_sql(journal, expression), partition_column
            ),
        )

    def _journaled_commit(
        self,
        journal: Journal,
        jobs: LocatedJobs | None,
        sql: str,
        address: RelationAddress,
        *,
        statement: Callable[[], str] | None = None,
    ) -> None:
        """One query that mutates a target, as a call: under the publication's next id when it
        names its jobs (asked for again on replay), else under the journal's. ``sql`` is what
        the journal fingerprints, and the query submitted unless ``statement`` gives it."""
        journal.call_job(
            self.backend.client,
            COMMIT,
            sql,
            statement=statement or (lambda: sql),
            location=lambda: self._journal_location(journal, address.namespace),
            complete=_nothing,
            answer=_no_answer,
            publication=jobs,
        )

    def _journaled_scratch(self, journal: Journal, expression: ir.Table) -> ir.Table:
        suffix = journal.table_suffix(journal.position)
        address = self.address(name=f"_segmentstream_scratch_{suffix}")

        def statement() -> str:
            self.ensure_namespace(address.namespace)
            # The same seven-day expiry as an unjournaled scratch table: the fallback should
            # the step never finish.
            expiry = datetime.now(UTC) + _SCRATCH_LIFETIME
            return _create_table_sql(address, self._uploaded_sql(journal, expression), expiry)

        def complete(job: Any, rows: Any) -> tuple[int, ir.Table]:
            created = self.backend.table(
                address.name, database=(address.catalog, address.namespace)
            )
            index = journal.schema_index(created.schema())
            return index, self._recorded_scratch(journal, address, index)

        try:
            return journal.call_job(
                self.backend.client,
                SCRATCH,
                _stable_sql(self.backend, expression),
                statement=statement,
                location=lambda: self._journal_location(journal, address.namespace),
                complete=complete,
                answer=lambda index, job: self._recorded_scratch(journal, address, index),
                target=(address.namespace, address.name),
            )
        except WarehouseMaterializationError:
            raise
        except Exception as error:
            raise materialization_error(
                "Could not materialize warehouse scratch.", error
            ) from error

    def _recorded_scratch(self, journal: Journal, address: RelationAddress, index: int) -> ir.Table:
        """The reference of a scratch table from its recorded schema; or, when Ibis cannot read
        back a type it wrote there (a struct field whose name it does not parse), the table
        loaded again, which works until the function releases it."""
        try:
            schema = journal.schema(index)
        except Exception:  # noqa: BLE001 - a recorded type Ibis writes and cannot read
            loaded: ir.Table = self.backend.table(
                address.name, database=(address.catalog, address.namespace)
            )
            found = [[str(name), str(dtype)] for name, dtype in loaded.schema().items()]
            if found != journal.schema_fields(index):
                raise WarehouseMaterializationError(
                    f"Warehouse scratch {address.qualified_name} no longer has the columns it "
                    "was created with."
                ) from None
            return loaded
        return self._scratch_reference(address, schema)

    def _scratch_reference(self, address: RelationAddress, schema: Any) -> ir.Table:
        """The table Ibis would load for a scratch table, built from its recorded name and
        schema without a request, so it holds even after the table was released."""
        from ibis.expr import operations as ops

        node = ops.DatabaseTable(
            address.name,
            schema=schema,
            source=self.backend,
            namespace=ops.Namespace(catalog=address.catalog, database=address.namespace),
        )
        table: ir.Table = node.to_expr()
        return table

    def _journaled_release(self, journal: Journal, name: str) -> None:
        owner = journal.scratch_owner(name)
        if owner is None:
            raise WarehouseMaterializationError("Only owned scratch tables can be released.")
        number, namespace = owner
        address = self.address(name=name, namespace=namespace)
        sql = f"DROP TABLE IF EXISTS `{address.qualified_name}`"
        try:
            journal.call_job(
                self.backend.client,
                RELEASE,
                sql,
                statement=lambda: sql,
                location=lambda: self._journal_location(journal, address.namespace),
                complete=lambda job, rows: (number, None),
                answer=_no_answer,
            )
        except WarehouseMaterializationError:
            raise
        except Exception as error:
            raise materialization_error("Could not release warehouse scratch.", error) from error

    def _journaled_execute(self, journal: Journal, expression: ir.Expr, limit: int | None) -> Any:
        try:
            expression = self._stable_memtables(expression)
            backend = self.backend
            client = backend.client
            storage = getattr(backend, "storage_client", None)
            query = expression.as_table()

            def complete(job: Any, rows: Any) -> tuple[Any, Any]:
                arrow = rows.to_arrow(progress_bar_type=None, bqstorage_client=storage)
                scalar = encode_scalar(arrow) if isinstance(expression, ir.Scalar) else None
                return scalar, execute_result(expression, arrow)

            def answer(scalar: Any, job: JobRef) -> Any:
                if scalar is not None:
                    return execute_result(expression, decode_scalar(scalar))
                return execute_result(expression, reread(client, job, storage))

            return journal.call_job(
                client,
                QUERY,
                _stable_sql(backend, query, limit),
                statement=lambda: self._uploaded_sql(journal, query, limit),
                location=lambda: self._query_location(journal),
                complete=complete,
                answer=answer,
            )
        except WarehouseMaterializationError:
            raise
        except Exception as error:
            raise materialization_error("Warehouse query execution failed.", error) from error

    def teardown_after_execution(self, context: dg.InitResourceContext) -> None:
        del context
        # Teardown follows IO-manager publication; model results may still refer to
        # scratch tables until that write finishes. Preserve any primary failure.
        for address in tuple(self._scratch_tables.values()):
            try:
                self.backend.drop_table(address.name, database=address.namespace, force=True)
            except Exception:
                logging.getLogger(__name__).exception(
                    "Could not clean up warehouse scratch table %s", address.qualified_name
                )
        self._scratch_tables.clear()
        self._ensured_namespaces.clear()
        self._memtables.clear()
        self._leg_uploads.clear()
        if self._backend is None:
            return
        backend = self._backend
        self._backend = None
        disconnect = getattr(backend, "disconnect", None)
        if callable(disconnect):
            disconnect()


def _connect_bigquery(configuration: WarehouseRuntimeConfiguration) -> Any:
    from segmentstream._google_credentials import managed_google_credentials

    if configuration.engine != "bigquery":
        raise AssertionError("Warehouse configuration admitted an unsupported engine.")
    credentials = managed_google_credentials()
    options = {"credentials": credentials} if credentials is not None else {}
    backend = ibis.bigquery.connect(
        project_id=configuration.catalog,
        dataset_id=configuration.default_namespace,
        location=configuration.location,
        **options,
    )
    # The engine's own requests about its jobs and its cleanup keep to their deadlines at the
    # transport; every other request goes as the client sends it.
    bound_requests(backend.client)
    return backend


def _get_bigquery_table(backend: Any, address: RelationAddress) -> Any | None:
    try:
        return backend.client.get_table(address.qualified_name)
    except Exception as error:
        if getattr(error, "code", None) == 404:
            return None
        raise


def _validate_bigquery_date_partition(
    table: Any,
    *,
    address: RelationAddress,
    partition_column: str,
) -> None:
    time_partitioning = getattr(table, "time_partitioning", None)
    actual_column = getattr(time_partitioning, "field", None)
    partition_type = str(getattr(time_partitioning, "type_", "")).upper()
    field_types = {
        getattr(field, "name", None): str(getattr(field, "field_type", "")).upper()
        for field in getattr(table, "schema", ())
    }
    if (
        actual_column != partition_column
        or partition_type != "DAY"
        or field_types.get(partition_column) != "DATE"
    ):
        raise WarehouseMaterializationError(
            f"Warehouse relation {address.qualified_name} must use native daily "
            f"DATE partitioning on column {partition_column!r}."
        )


__all__ = ["WarehouseResource"]


#: How long a worker waits, at most, for a job it asked BigQuery to cancel to stop: BigQuery
#: stops one a moment after it is asked, not at once.
CANCEL_WAIT_SECONDS = 30.0


def _work_of(journal: Journal) -> _deadline.Deadline:
    """The deadline of the work a journal belongs to: its leg's budget; else the one in force,
    or the fixed bound."""
    budget = journal.budget
    return budget.work() if budget is not None else _deadline.bounded()


def _cleanup_deadline(journal: Journal) -> _deadline.Deadline:
    """The one deadline of a step's cleanup: :data:`CLEANUP_SECONDS` from now, never past what
    the leg's invocation affords before its outcome is recorded."""
    return _work_of(journal).ending(CLEANUP_SECONDS)


#: The first pause between two requests of that wait, which doubles up to the second; and the
#: most lookups it makes, which the pauses keep well above what the wait's bound allows.
_CANCEL_POLL_SECONDS = 0.5
_CANCEL_POLL_MAX_SECONDS = 4.0
_CANCEL_LOOKUPS = 32

#: How long a staging table outlives the write, or the last leg, that needed it, should
#: nothing drop it; and how long a scratch table does.
_STAGING_LIFETIME = timedelta(days=1)
_SCRATCH_LIFETIME = timedelta(days=7)


def _staging_expiration() -> datetime:
    """When a staging table expires should nothing drop it: a day from its creation."""
    return datetime.now(UTC) + _STAGING_LIFETIME


def _drop_staging(backend: Any, staging: RelationAddress) -> None:
    """Drops a write's staging table; one that cannot be dropped is left to its expiration.

    It never raises: the write's own outcome is what its caller sees, success or failure, and
    with it whether a failure is transient. A failed drop is logged apart from it.
    """
    try:
        backend.drop_table(staging.name, database=staging.namespace, force=True)
    except Exception:
        logging.getLogger(__name__).exception(
            "Could not drop warehouse staging table %s; it expires on its own",
            staging.qualified_name,
        )


def _staging_address(address: RelationAddress, suffix: str | None = None) -> RelationAddress:
    """A table beside the target, unique to one write, that holds its dates until they commit.

    Under a journal ``suffix`` names it from the step's attempt and the call's number, so a
    later leg of the attempt finds it; otherwise it is random.
    """
    suffix = suffix or uuid4().hex
    prefix = "_segmentstream_"
    maximum_source_length = 1_024 - len(prefix) - len(suffix) - 1
    return RelationAddress(
        catalog=address.catalog,
        namespace=address.namespace,
        name=f"{prefix}{address.name[:maximum_source_length]}_{suffix}",
    )


def _create_sql(
    backend: Any,
    address: RelationAddress,
    expression: ir.Table,
    partition_column: str | None,
) -> str:
    """The ``CREATE OR REPLACE TABLE ... AS`` Ibis would run for the expression, to run under a
    job id."""
    return _replacement_sql(address, _prepared_sql(backend, expression), partition_column)


def _replacement_sql(address: RelationAddress, select: str, partition_column: str | None) -> str:
    """Replaces the table at ``address`` with what ``select`` returns."""
    partition = f" PARTITION BY `{partition_column}`" if partition_column is not None else ""
    return f"CREATE OR REPLACE TABLE `{address.qualified_name}`{partition} AS {select}"


def _prepared_sql(backend: Any, expression: ir.Expr, limit: int | None = None) -> str:
    """The SQL Ibis would submit for the expression, after what it does before executing one
    (uploading in-memory tables to its session, say)."""
    run_hooks = getattr(backend, "_run_pre_execute_hooks", None)
    if run_hooks is not None:
        run_hooks(expression)
    return _compile(backend, expression, limit)


def _compile(backend: Any, expression: ir.Expr, limit: int | None = None) -> str:
    compiled = (
        backend.compile(expression) if limit is None else backend.compile(expression, limit=limit)
    )
    return str(compiled)


def _stable_sql(backend: Any, expression: ir.Expr, limit: int | None = None) -> str:
    """The expression's SQL as a journal fingerprints it: what Ibis compiles, without the
    session it qualifies in-memory tables with, which differs between connections, so a leg
    checks a call without opening a session, with the names Ibis generates at random numbered
    (:func:`_numbered_generated_names`) and the columns a star leaves out in name order
    (:func:`_ordered_exclusions`), so a leg that compiles the same expression again, in another
    process, asks for the same call."""
    to_sqlglot = getattr(getattr(backend, "compiler", None), "to_sqlglot", None)
    if to_sqlglot is None:
        return _numbered_generated_names(_compile(backend, expression, limit))
    query = to_sqlglot(expression, limit=limit)
    queries = query if isinstance(query, list) else [query]
    numbers: dict[str, int] = {}
    return ";\n".join(
        _ordered_exclusions(_numbered_identifiers(part, numbers)).sql(backend.dialect, pretty=True)
        for part in queries
    )


#: A name Ibis's compiler generates for an alias it introduces (``ibis.util.gen_name``), such as
#: the BigQuery compiler's for an array's elements in ``contains``, ``index``, ``map`` or a
#: range: a namespace and a random ``uuid4`` in base32, new in every compilation. In-memory tables
#: are named the same way, and keep their names: under a journal a table's name is its content.
_GENERATED_NAME = re.compile(r"\b(ibis_[a-z0-9_]+?)_([a-z2-7]{26})\b")


def _numbered(name: str, numbers: dict[str, int]) -> str:
    """``name`` numbered in order of first appearance among ``numbers`` when Ibis generated it
    at random, otherwise as it is."""
    match = _GENERATED_NAME.fullmatch(name)
    if match is None or match[1].endswith("_memtable"):
        return name
    return f"{match[1]}_{numbers.setdefault(name, len(numbers))}"


def _numbered_identifiers(query: Any, numbers: dict[str, int]) -> Any:
    """A copy of the sqlglot ``query`` with each identifier Ibis generated at random numbered
    (:func:`_numbered`): the same expression compiled in another leg, or another process, then
    has the same text. Renaming an alias changes nothing a query does, and only identifiers are
    renamed, so a string literal that happens to look like a generated name stays as written."""
    import sqlglot.expressions as sge

    def number(node: Any) -> Any:
        if isinstance(node, sge.Identifier):
            renamed = _numbered(node.name, numbers)
            if renamed != node.name:
                return sge.Identifier(this=renamed, quoted=node.args.get("quoted"))
        return node

    return query.transform(number)


def _ordered_exclusions(query: Any) -> Any:
    """The sqlglot ``query`` with the columns of each ``* EXCEPT (...)`` in name order. Ibis keeps
    the columns ``drop`` removes in a frozenset, which a process iterates in the order its string
    hashing gives, so another leg writes them in another order (#2547). Which columns a star
    leaves out does not depend on their order. Orders the tree in place: callers pass the copy
    :func:`_numbered_identifiers` made."""
    import sqlglot.expressions as sge

    for star in query.find_all(sge.Star):
        for key in ("except_", "except"):
            excluded = star.args.get(key)
            if isinstance(excluded, list) and len(excluded) > 1:
                star.set(key, sorted(excluded, key=lambda column: column.sql()))
    return query


def _numbered_generated_names(sql: str) -> str:
    """``sql`` with each name Ibis generated at random numbered (:func:`_numbered`), for a
    backend whose compiler offers no sqlglot tree: the text is all there is, so a string literal
    that looks like a generated name is numbered too."""
    numbers: dict[str, int] = {}
    return _GENERATED_NAME.sub(lambda match: _numbered(match[0], numbers), sql)


def _create_table_sql(address: RelationAddress, select: str, expiration: datetime) -> str:
    """Creates a table from a query, expiring at ``expiration`` should nothing drop it."""
    return (
        f"CREATE TABLE `{address.qualified_name}` "
        f"OPTIONS (expiration_timestamp=TIMESTAMP '{expiration.isoformat(sep=' ')}') "
        f"AS {select}"
    )


#: How often a content-named in-memory table is uploaded, or found held and kept, before the
#: call gives up, retryably: each round lost means the table expired in between.
_MEMTABLE_ROUNDS = 3
#: The name Ibis gives an in-memory table it names itself: a namespace and a random id.
_RANDOM_MEMTABLE = re.compile(r"(_?ibis_[A-Za-z_][A-Za-z_0-9]*_memtable_)[a-z0-9]{26}")


def _upload_memtable(backend: Any, upload: Callable[[Any], None], node: Any) -> None:
    """Uploads a content-named in-memory table, unless the session dataset holds it already:
    BigQuery refuses a ``WRITE_EMPTY`` upload into a table that holds rows with a 409, when it
    receives the upload or when another upload of the table finished first. A table held
    already gets its expiry pushed a day ahead, so it outlives the leg that reuses it; one that
    expired in between is uploaded again."""
    from google.api_core.exceptions import Conflict, NotFound

    for _ in range(_MEMTABLE_ROUNDS):
        try:
            upload(node)
            return
        except Conflict:
            pass
        bq = _bigquery()
        table = bq.Table(bq.TableReference(backend._session_dataset, node.name))
        table.expires = datetime.now(UTC) + _STAGING_LIFETIME
        try:
            backend.client.update_table(table, ["expires"])
            return
        except NotFound:
            continue  # it expired since the upload was refused
    raise TransientWarehouseError(
        f"In-memory table {node.name} kept expiring while it was uploaded and reused."
    )


def _content_digest(node: Any) -> bytes:
    """A digest of an in-memory table's schema and rows."""
    import pyarrow as pa

    table = node.data.to_pyarrow(node.schema)
    sink = pa.BufferOutputStream()
    with pa.ipc.new_stream(sink, table.schema) as writer:
        writer.write_table(table)
    digest = hashlib.sha256(str(node.schema).encode())
    digest.update(sink.getvalue().to_pybytes())
    return digest.digest()


def _bigquery() -> Any:
    from google.cloud import bigquery

    return bigquery


def _without_publication() -> AbstractContextManager[PublicationJobs | None]:
    return nullcontext(None)


def _nothing(job: Any, rows: Any) -> tuple[None, None]:
    """A call's result when it is the job's success alone: nothing recorded, nothing returned."""
    return None, None


def _no_answer(value: Any, job: JobRef) -> None:
    return None


def _partitioning(table: Any | None) -> list[str | None] | None:
    """What validating a target's daily partitioning reads from its metadata, as a journal
    keeps it: the partition field, its type and the field's column type."""
    if table is None:
        return None
    time_partitioning = getattr(table, "time_partitioning", None)
    field = getattr(time_partitioning, "field", None)
    field_types = {
        getattr(column, "name", None): str(getattr(column, "field_type", ""))
        for column in getattr(table, "schema", ())
    }
    return [field, str(getattr(time_partitioning, "type_", "")), field_types.get(field, "")]


def _partitioned(recorded: list[str | None] | None) -> Any | None:
    """Metadata a journal recorded, in the shape :func:`_validate_bigquery_date_partition`
    reads."""
    if recorded is None:
        return None
    field, partition_type, field_type = recorded
    return SimpleNamespace(
        time_partitioning=SimpleNamespace(field=field, type_=partition_type),
        schema=[SimpleNamespace(name=field, field_type=field_type)],
    )
