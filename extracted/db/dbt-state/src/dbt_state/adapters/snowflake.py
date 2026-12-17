from __future__ import annotations

import re
import time
import typing as t
from collections import defaultdict
from concurrent.futures import Future
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from dbt.adapters.base.relation import BaseRelation
from query_cache_common.utils import extract_fqn_parts
from sqlglot import exp
from typing_extensions import override

from dbt_state import events
from dbt_state.adapters.base import BaseAdapterExtension
from dbt_state.adapters.common import (
    ViewDefinition,
    ViewFetchResult,
    build_information_schema_filter,
    group_tables_by_catalog,
)
from dbt_state.utils import set_invocation_context

if t.TYPE_CHECKING:
    from dbt.contracts.graph.nodes import ManifestNode

# A broad `table_schema IN (...)` / `(...) OR (...)` INFORMATION_SCHEMA fetch taking longer than this
# triggers a one-time hint that a dedicated `snowflake_metadata_warehouse` would speed it up.
_SLOW_METADATA_QUERY_WARNING_THRESHOLD_SECONDS = 15.0


# When prefetching last-modified metadata across several schemas we can either issue one broad
# `table_schema IN (...)` scan or one pruned `table_schema = 'S'` point query per schema. A
# `table_schema IN (...)` predicate loses single-schema pruning and forces a full scan of the whole
# database, so its cost grows with the DB's *schema count* (not the
# number of schemas we asked for), while each single-eq point query prunes and stays flat regardless
# of DB size. The two measured curves are:
#   - POINT_QUERY_SECONDS: one pruned `table_schema = 'S'` query is ~0.71s, flat at any DB size.
#   - IN_SCAN_SECONDS_PER_1000_SCHEMAS: the broad `IN (...)` full scan grows ~2.5s per 1,000 schemas
#     present in the database.
# Fetching D schemas one-by-one costs ~D * POINT_QUERY_SECONDS, so it beats the single `IN` scan once
# the database holds more than ~(POINT_QUERY_SECONDS / IN_SCAN_SECONDS_PER_SCHEMA) schemas per fetched
# schema. That per-fetched-schema crossover is CROSSOVER_N_PER_FETCHED_SCHEMA (~284); the probe simply
# asks "does this database have at least CROSSOVER_N_PER_FETCHED_SCHEMA * D schemas?".
POINT_QUERY_SECONDS = 0.71  # measured: one `table_schema = 'S'` query, flat
IN_SCAN_SECONDS_PER_1000_SCHEMAS = 2.5  # measured: broad `IN (...)` scan slope, per 1,000 schemas
IN_SCAN_SECONDS_PER_SCHEMA = IN_SCAN_SECONDS_PER_1000_SCHEMAS / 1000
CROSSOVER_N_PER_FETCHED_SCHEMA = round(POINT_QUERY_SECONDS / IN_SCAN_SECONDS_PER_SCHEMA)  # 284
MAX_SHOW_LIMIT = 10000  # Snowflake hard cap on SHOW ... LIMIT
# At or below this many fetched schemas, D point queries cost at most ~D * POINT_QUERY_SECONDS (a
# few seconds) — cheap and bounded — so we always fetch sequentially and skip the schema-count probe
# entirely, sidestepping both the probe round-trip and any risk of a broad IN scan on a large DB.
ALWAYS_SEQUENTIAL_MAX_SCHEMAS = 4


def _schema_probe_limit(num_schemas: int) -> int:
    return min(CROSSOVER_N_PER_FETCHED_SCHEMA * num_schemas, MAX_SHOW_LIMIT)


class SnowflakeAdapterExtension(BaseAdapterExtension):
    DEFAULT_SCHEMA_NAME: str | None = "public"
    SYSTEM_METADATA_CATALOGS: t.ClassVar[t.List[str]] = ["snowflake"]

    def __init__(self, *args: t.Any, **kwargs: t.Any) -> None:
        super().__init__(*args, **kwargs)
        self._get_view_ddl_override: t.Optional[str] = kwargs.get("get_view_ddl_override")
        self._metadata_warehouse: t.Optional[str] = kwargs.get("metadata_warehouse")
        self._adaptive_metadata_fetch: bool = kwargs.get("adaptive_metadata_fetch", True)

        # Emit the "slow metadata query" hint at most once per run. Fired from executor threads, so a
        # rare race may surface a single duplicate, which is harmless for an informational warning.
        self._slow_metadata_query_warning_emitted: bool = False

    @property
    def use_heuristic_clock_for_last_modified(self) -> bool:
        return True

    def current_timestamp_utc(self) -> datetime:
        return self.execute("SELECT SYSDATE()", fetch=True).rows[0][0].replace(tzinfo=timezone.utc)

    @override
    def get_relation_table_type(
        self, node: ManifestNode, relation: BaseRelation
    ) -> t.Optional[str]:
        from dbt.adapters.snowflake.relation import SnowflakeRelation, SnowflakeRelationType

        assert isinstance(relation, SnowflakeRelation)

        if not relation.type or relation.type not in (
            SnowflakeRelationType.DynamicTable,
            SnowflakeRelationType.Table,
        ):
            # views, CTE's, external etc are unimplemented
            return None

        config = node.config

        transient_explicitly_set_true: bool = config.get("transient", False)
        # older dbt-snowflake (e.g. 1.8.x) relations lack is_iceberg_format
        is_iceberg = getattr(relation, "is_iceberg_format", False)

        if relation.type == SnowflakeRelationType.DynamicTable:
            if is_iceberg:
                return "DYNAMIC ICEBERG TABLE"

            # the Snowflake adapter does not create dynamic tables as transient by default, just normal ones
            # note that DYNAMIC ICEBERG TABLE'S also cannot be transient
            return (
                "DYNAMIC TABLE" if not transient_explicitly_set_true else "TRANSIENT DYNAMIC TABLE"
            )

        if is_iceberg:
            # Note: iceberg tables cannot be transient
            return "ICEBERG TABLE"
        if transient_explicitly_set_true or config.get("transient", True):
            # dbt-snowflake creates transient tables unless the user explicitly opts out
            return "TRANSIENT TABLE"

        return "TABLE"

    def prefetch_last_modified_epochs(
        self,
        table_fqns: t.Collection[str],
        table_overrides: t.Optional[t.Dict[str, t.Callable[[], int]]] = None,
    ) -> Future[None]:
        """Batch-prefetch last modified timestamps for the given table FQNs into the cache.

        Claims cache entries, then fetches *all* rows from ``INFORMATION_SCHEMA.TABLES``
        for every distinct (catalog, schema) pair derived from the input FQNs. This avoids
        per-table filtering and warms the cache for neighbouring tables that will likely be
        needed later. The query runs on a background thread via the adapter's executor.
        On error, all claimed entries are cancelled so on-demand fetches can proceed normally.

        Args:
            table_fqns: Fully qualified, quoted table name strings to prefetch.
            table_overrides: Map of normalized fqn -> custom last_modified function. May contain fqns that are
                not in :table_fqns; those are not fetched, and their default timestamps are kept out of the cache

        Returns:
            A Future that completes when the prefetch is done.
        """
        if not table_fqns:
            return super().prefetch_last_modified_epochs(table_fqns)

        events.fire_info_event("Fetching freshness metadata")

        claimed_fqns_by_catalog: t.Dict[str, t.List[str]] = defaultdict(list)
        claimed_fqns_by_schema: t.Dict[t.Tuple[str, str], t.List[str]] = defaultdict(list)
        schemas_by_catalog: t.Dict[str, t.Set[str]] = defaultdict(set)
        fqns_with_custom_last_modified = table_overrides or {}

        with self._last_modified_epoch_cache as cache:
            for raw_fqn in table_fqns:
                table = self._to_fqn(raw_fqn)
                fqn = self._sql(table)
                if cache.claim_if_available(fqn):
                    claimed_fqns_by_catalog[table.catalog].append(fqn)
                    claimed_fqns_by_schema[table.catalog, table.db].append(fqn)
                    schemas_by_catalog[table.catalog].add(table.db)

        if not claimed_fqns_by_catalog:
            return super().prefetch_last_modified_epochs(table_fqns)

        def _prefetch_for_catalog(
            catalog: str, schemas: t.List[str], claimed_fqns: t.List[str]
        ) -> None:
            set_invocation_context()
            if self._dbt_released_thread_connection():
                events.fire_debug_event(
                    "Skipping last modified prefetch for {}: dbt released its connections",
                    catalog,
                )
                with self._last_modified_epoch_cache as cache:
                    cache.fulfill_many({fqn: None for fqn in claimed_fqns})
                return

            try:
                self._ensure_thread_connection("prefetch_last_modified_timestamps")

                start = time.monotonic()
                if self._adaptive_metadata_fetch and self._should_fetch_schemas_sequentially(
                    catalog, len(schemas)
                ):
                    raw = {}
                    for schema in sorted(schemas):
                        raw.update(
                            self._fetch_last_modified_epochs_from_schemas_in_catalog(
                                catalog, [schema]
                            )
                        )
                else:
                    raw = self._fetch_last_modified_epochs_from_schemas_in_catalog(catalog, schemas)

                # Warn (once) when the *cumulative* metadata fetch is slow — a single broad scan or the
                # full sequence of per-schema point queries. Timing lives here rather than inside
                # _fetch_last_modified_epochs_from_schemas_in_catalog so the sequential loop is judged by
                # its total runtime, not by each individually-fast per-schema query.
                self._maybe_warn_slow_metadata_query(time.monotonic() - start)

                result = {
                    fqn: last_modified
                    for fqn, last_modified in raw.items()
                    if fqn not in fqns_with_custom_last_modified
                }

                with self._last_modified_epoch_cache as cache:
                    cache.fulfill_many(result)
                    for fqn in claimed_fqns:
                        if fqn not in result and fqn not in fqns_with_custom_last_modified:
                            cache.fulfill(fqn, None)
            except Exception as e:
                # if a database error occured, cache None for all the fqn's that were requested
                # this assumes that the same database error will occur in the execute phase which
                # will result in None being returned anyway, so may as well cache it now
                with self._last_modified_epoch_cache as cache:
                    cache.fulfill_many({fqn: None for fqn in claimed_fqns})
                if self._dbt_released_thread_connection():
                    events.fire_debug_event(
                        "Last modified prefetch for {} interrupted: dbt released its connections: {}",
                        catalog,
                        str(e),
                    )
                    return
                events.fire_warn_event_suboptimal(
                    "Failed to prefetch last modified timestamps: {}", str(e)
                )

        def _prefetch_for_custom_last_modified(
            fqn: str, last_modified_fn: t.Callable[[], int]
        ) -> None:
            set_invocation_context()
            if self._dbt_released_thread_connection():
                events.fire_debug_event(
                    "Skipping custom freshness override for {}: dbt released its connections", fqn
                )
                with self._last_modified_epoch_cache as cache:
                    cache.fulfill(fqn, None)
                return

            try:
                self._ensure_thread_connection("prefetch_custom_last_modified")
                epoch = last_modified_fn()
                with self._last_modified_epoch_cache as cache:
                    cache.fulfill(fqn, epoch)
            except Exception as e:
                with self._last_modified_epoch_cache as cache:
                    cache.fulfill(fqn, None)
                if self._dbt_released_thread_connection():
                    events.fire_debug_event(
                        "Custom freshness override for {} interrupted: dbt released its connections: {}",
                        fqn,
                        str(e),
                    )
                    return
                events.fire_warn_event_suboptimal(
                    "Failed to prefetch last modified timestamp for {} using custom freshness override: {}",
                    fqn,
                    str(e),
                )

        futures: t.List[Future] = []
        if self._metadata_warehouse:
            # A dedicated metadata warehouse is configured, so fan out one query per schema instead
            # of a single per-catalog `IN (...)` scan. Single-schema INFORMATION_SCHEMA queries are
            # far more selective (and faster) than a broad multi-schema scan, and the extra
            # concurrency they create is isolated to the dedicated warehouse rather than competing
            # with model execution on the main warehouse.
            for (catalog, schema), claimed in claimed_fqns_by_schema.items():
                futures.append(
                    self._executor.submit(_prefetch_for_catalog, catalog, [schema], claimed)
                )
        else:
            for catalog, schemas in schemas_by_catalog.items():
                futures.append(
                    self._executor.submit(
                        _prefetch_for_catalog,
                        catalog,
                        list(schemas),
                        claimed_fqns_by_catalog[catalog],
                    )
                )

        for claimed_fqns_in_catalog in claimed_fqns_by_catalog.values():
            for fqn in claimed_fqns_in_catalog:
                if fqn in fqns_with_custom_last_modified:
                    futures.append(
                        self._executor.submit(
                            _prefetch_for_custom_last_modified,
                            fqn,
                            fqns_with_custom_last_modified[fqn],
                        )
                    )

        def _wait_all() -> None:
            for f in futures:
                f.result()

        # this does occupy an extra executor slot but it's also simple to implement and results
        # in minimal bookkeeping / dealing with protecting a counter variable / dealing with
        # error handling if executor.submit() throws an exception in an interation of the loop above
        return self._executor.submit(_wait_all)

    def _should_fetch_schemas_sequentially(self, catalog: str, num_schemas: int) -> bool:
        """Decide whether to run per-schema point queries sequentially instead of one broad IN scan.

        Runs `SHOW TERSE SCHEMAS IN DATABASE "<catalog>" LIMIT T` (T = _schema_probe_limit).
        Returns True when the probe returns exactly T rows (the database has N >= T schemas, so
        sequential point queries are expected to be cheaper); returns False otherwise. On any
        exception, returns False (fall back to the IN scan). Emits one fire_debug_event describing
        the decision (sequential / IN / probe-failed) including num_schemas, T, and the observed row
        count. Returns True without probing when num_schemas <= ALWAYS_SEQUENTIAL_MAX_SCHEMAS.
        """
        if num_schemas <= ALWAYS_SEQUENTIAL_MAX_SCHEMAS:
            return True

        threshold = _schema_probe_limit(num_schemas)
        query = f'SHOW TERSE SCHEMAS IN DATABASE "{catalog}" LIMIT {threshold}'

        try:
            observed = len(self.execute(query, fetch=True).rows)
        except Exception as e:
            events.fire_debug_event(
                "Schema-count probe failed for catalog {} (fetching {} schemas, threshold {}); "
                "falling back to a single IN scan: {}",
                catalog,
                num_schemas,
                threshold,
                str(e),
            )
            return False

        # Cap behavior: when CROSSOVER_N_PER_FETCHED_SCHEMA * num_schemas exceeds MAX_SHOW_LIMIT
        # (num_schemas above ~35), `threshold` is clamped to MAX_SHOW_LIMIT, so a saturated probe
        # only proves the database has >= MAX_SHOW_LIMIT schemas — not the full
        # CROSSOVER_N_PER_FETCHED_SCHEMA * num_schemas crossover. We deliberately still choose
        # sequential there: the database is very large and its true schema count is unknown, so the
        # broad IN scan's cost grows without bound in that count while sequential stays bounded at
        # ~POINT_QUERY_SECONDS * num_schemas. In the narrow band where N sits between MAX_SHOW_LIMIT
        # and the true crossover this can pick sequential when a scan would have been marginally
        # cheaper, but that overpay is bounded and small next to the unbounded cost of scanning a
        # genuinely huge database.
        sequential = observed == threshold
        events.fire_debug_event(
            "Schema-count probe for catalog {} (fetching {} schemas, threshold {}) observed {} "
            "schemas; using {} strategy",
            catalog,
            num_schemas,
            threshold,
            observed,
            "sequential point-query" if sequential else "single IN scan",
        )
        return sequential

    def _maybe_warn_slow_metadata_query(self, elapsed_seconds: float) -> None:
        """Hint (once per run) that a dedicated metadata warehouse would speed up slow
        INFORMATION_SCHEMA fetches. Only fires when one is not already configured, since setting it
        is the fix: it routes these queries to an isolated warehouse and fans them out per schema.
        """
        if (
            self._metadata_warehouse
            or self._slow_metadata_query_warning_emitted
            or elapsed_seconds < _SLOW_METADATA_QUERY_WARNING_THRESHOLD_SECONDS
        ):
            return

        self._slow_metadata_query_warning_emitted = True
        events.fire_warn_event(
            "Fetching table metadata (e.g., last modified timestamps) from INFORMATION_SCHEMA took "
            "{}s. Set the `metadata_warehouse` config to route "
            "these introspection queries to a dedicated warehouse. This will lead to better parallelism "
            "and reduced contention, resulting in these queries being executed significantly faster.",
            round(elapsed_seconds, 1),
        )

    @override
    def keeps_freshness_when_unresolvable(self, object_type: t.Optional[str]) -> bool:
        return object_type is not None and object_type.upper() == "BASE TABLE"

    def _fetch_last_modified_epochs_from_schemas_in_catalog(
        self, catalog: str, schemas: t.List[str]
    ) -> dict[str, t.Optional[int]]:
        """Fetch last modified epochs for all tables in the given schemas under the given catalog.

        Builds a SELECT query with a `table_schema IN (...)` filter covering all schemas requested
        for that catalog.
        """

        schemas = sorted(schemas)
        schema_filter = (
            exp.column("table_schema").isin(*schemas, copy=False)
            if len(schemas) > 1
            else exp.column("table_schema").eq(schemas[0])
        )
        query = f"""
        SELECT
            table_catalog,
            table_schema,
            table_name,
            DATE_PART(EPOCH_MILLISECOND, last_altered) AS last_modified_epoch,
            table_type
        FROM "{catalog}".INFORMATION_SCHEMA.TABLES
        WHERE
            {self._sql(schema_filter)}
        """

        rows = self.execute(query, fetch=True).rows

        result: dict[str, t.Optional[int]] = {}
        object_types: t.Dict[str, str] = {}
        for catalog, schema, name, last_modified_epoch, object_type in rows:
            fqn = self._build_fqn_from_row(catalog, schema, name)
            result[fqn] = int(last_modified_epoch) if last_modified_epoch is not None else None
            if object_type is not None:
                object_types[fqn] = object_type
        with self._object_type_cache as cache:
            cache.fulfill_many(object_types)

        return result

    def _batch_tables_for_last_modified(
        self, tables: t.Collection[exp.Table]
    ) -> t.Collection[t.Collection[exp.Table]]:
        if not self._metadata_warehouse:
            return super()._batch_tables_for_last_modified(tables)

        # A dedicated metadata warehouse is configured, so fan out one on-demand last-modified query
        # per schema (parallelized across the executor), mirroring prefetch_last_modified_epochs.
        tables_by_schema: t.Dict[t.Tuple[str, str], t.List[exp.Table]] = defaultdict(list)
        for table in tables:
            tables_by_schema[table.catalog, table.db].append(table)
        return list(tables_by_schema.values())

    def _batch_tables_for_schemas(  # noqa: PLR6301
        self, tables: t.Collection[exp.Table]
    ) -> t.Collection[t.Collection[exp.Table]]:
        # Schemas are fetched with one `DESCRIBE TABLE` per table (a warehouse-independent metadata
        # op), so fan out one table per batch for maximal parallelism across the executor. The
        # metadata warehouse is already applied per-connection; DESCRIBE doesnt consume warehouse compute
        return [[table] for table in tables]

    def _fetch_last_modified_epochs(
        self, table_batch: t.Collection[exp.Table]
    ) -> dict[str, t.Optional[int]]:
        if not table_batch:
            return {}

        stages = [table for table in table_batch if self._is_stage(table)]
        if stages:
            tables = [table for table in table_batch if not self._is_stage(table)]
            return {
                **{
                    self._sql(stage): self._fetch_stage_last_modified_epoch(stage)
                    for stage in stages
                },
                **self._fetch_last_modified_epochs(tables),
            }

        queries = []
        tables_by_catalog = group_tables_by_catalog(table_batch, self.default_catalog)

        for catalog, tables in tables_by_catalog.items():
            # Build component filter from table objects
            filter_expr = build_information_schema_filter(
                tables, ("table_catalog", "table_schema", "table_name")
            )

            # note: we must incur the penalty of hitting INFORMATION_SCHEMA.TABLES (which includes both tables and views)
            # because the significantly faster options `SHOW TABLES`, `SHOW VIEWS` and `SHOW OBJECTS`
            # do not include the LAST_ALTERED timestamp
            query = f"""
            SELECT
                table_catalog,
                table_schema,
                table_name,
                DATE_PART(EPOCH_MILLISECOND, last_altered) AS last_modified_epoch,
                table_type
            FROM "{catalog}".INFORMATION_SCHEMA.TABLES
            WHERE
                {self._sql(filter_expr)}
            """
            queries.append(query)

        query = "UNION ALL\n".join(queries)

        try:
            start = time.monotonic()
            rows = self.execute(query, fetch=True).rows
            self._maybe_warn_slow_metadata_query(time.monotonic() - start)

            # ensure that we have an entry for all input tables, even if some are missing from information_schema
            # (can happen if theyre views OR we try to fetch last_modified for a table that doesnt exist yet)
            result: dict[str, t.Optional[int]] = {self._sql(t): None for t in table_batch}
            object_types: t.Dict[str, str] = {}
            for catalog, schema, name, last_modified_epoch, object_type in rows:
                fqn = self._build_fqn_from_row(catalog, schema, name)
                result[fqn] = int(last_modified_epoch) if last_modified_epoch is not None else None
                if object_type is not None:
                    object_types[fqn] = object_type
            with self._object_type_cache as cache:
                cache.fulfill_many(object_types)
            return result
        except Exception as e:
            events.fire_warn_event_suboptimal(
                "Failed to fetch table last modified timestamps for databases: '{}' {}",
                ", ".join(tables_by_catalog),
                str(e),
            )
            return {}

    def _fetch_stage_last_modified_epoch(self, stage: exp.Table) -> t.Optional[int]:
        """The latest last_modified of the files the stage reference reads, or None if there are
        none or they can't be listed (the server then treats the stage as modified now)."""
        pattern = stage.args.get("pattern")
        query = f"LIST {self._sql(stage.this)}" + (
            f" PATTERN = {self._sql(pattern)}" if pattern else ""
        )
        try:
            rows = self.execute(query, fetch=True).rows
            # last_modified is text, e.g. 'Mon, 11 Sep 2019 16:57:43 GMT'
            return max(
                (
                    int(parsedate_to_datetime(row["last_modified"]).timestamp() * 1000)
                    for row in rows
                ),
                default=None,
            )
        except Exception as e:
            events.fire_warn_event_suboptimal(
                "Failed to list files in stage '{}' {}", self._sql(stage), str(e)
            )
            return None

    def _fetch_schemas(
        self, table_batch: t.Collection[exp.Table]
    ) -> dict[str, t.Optional[t.Dict[str, str]]]:
        # We use `DESCRIBE TABLE` rather than INFORMATION_SCHEMA.COLUMNS because it is a
        # cloud-services metadata operation: it does not run on the warehouse (so it never queues
        # behind model execution) and its cost is per-object, whereas INFORMATION_SCHEMA.COLUMNS
        # scans the whole database's columns and gets dramatically slower as the database grows.
        # It also returns columns in ordinal order and yields directly usable DDL type strings
        # (e.g. `NUMBER(38,0)`), so no ordering or type parsing is needed.
        #
        # Each table is its own batch (see `_batch_tables_for_schemas`), so the base adapter fans
        # these single-table DESCRIBEs out across the executor.
        result: dict[str, t.Optional[t.Dict[str, str]]] = {}
        for table in table_batch:
            if self._is_stage(table):
                # Stages have no schema to describe
                continue
            fqn = self._sql(table)
            try:
                rows = self.execute(f"DESCRIBE TABLE {fqn}", fetch=True).rows
            except Exception as e:
                # A missing or inaccessible table is expected (e.g. a source that doesn't exist
                # yet); omit it so the caller records None, and don't emit a warning.
                events.fire_debug_event("DESCRIBE TABLE failed for {}: {}", fqn, str(e))
                continue
            # DESCRIBE TABLE columns are (name, type, kind, ...); keep only kind == 'COLUMN' so we
            # never capture non-column metadata rows (e.g. policies on some editions) as columns.
            result[fqn] = {row[0]: row[1] for row in rows if row[2] == "COLUMN"}
        return result

    def _fetch_view_definitions(self, table_batch: t.Collection[exp.Table]) -> ViewFetchResult:
        if not table_batch:
            return ViewFetchResult(definitions=[])

        fqns = [t.sql(dialect=self.dialect) for t in table_batch]

        query = _fetch_view_definition_script(fqns, get_ddl_override=self._get_view_ddl_override)

        try:
            rows = self.execute(f"EXECUTE IMMEDIATE $${query}$$", fetch=True).rows
            result = []
            unresolvable: t.Set[str] = set()
            for fqn, view_definition, error in rows:
                if view_definition is None:
                    # This message deliberately covers both tables and views as:
                    # - we don't know the object type before calling GET_DDL()
                    # - looking it up just for a nicer error message (or to avoid calling GET_DDL() for a table) has more overhead than just calling GET_DDL() on everything
                    events.fire_debug_event(
                        "Object definition is NULL for {}, skipping. This is typically caused by insufficient permissions to fetch the object's DDL. Error: {}",
                        fqn,
                        error,
                    )
                    # Collected so callers can treat these as always-stale (their last_altered does not reflect data changes)
                    unresolvable.add(fqn)
                    continue

                # skip tables, GET_DDL('VIEW', '<something>') still returns CREATE TABLE statements for tables...
                if is_table_ddl(view_definition):
                    continue

                catalog, schema, _ = extract_fqn_parts(fqn, dialect=self.dialect)

                result.append(
                    ViewDefinition(
                        fqn=fqn,
                        definition=view_definition,
                        dialect=self.dialect,
                        default_catalog=catalog,
                        default_schema=schema,
                    )
                )
            return ViewFetchResult(definitions=result, unresolvable=unresolvable)
        except Exception as e:
            events.fire_warn_event_suboptimal("Failed to fetch view definitions: {}", str(e))
            return ViewFetchResult(definitions=[])

    def _dbt_released_thread_connection(self) -> bool:
        """Whether dbt released this thread's connection, e.g. via cleanup_connections() at the end of the run.

        Prewarmed connections are only released by dbt once it no longer needs dbt State, so any
        background work still running on this thread is no longer needed either.
        """
        return self._connection_acquired and self.adapter.connections.get_if_exists() is None

    def _ensure_thread_connection(self, name: str, force: bool = False) -> None:
        was_acquired = self._connection_acquired
        super()._ensure_thread_connection(name, force)
        if self._metadata_warehouse and not was_acquired:
            self.execute(f"USE WAREHOUSE {self._metadata_warehouse}")


TABLE_REGEX = re.compile(
    r"""
    ^\s*create\b
    (?:\s+(?!table\b)\w+)*
    \s+table\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def is_table_ddl(ddl_str: str) -> bool:
    if not ddl_str or not ddl_str.strip():
        return False

    return bool(TABLE_REGEX.match(ddl_str))


def _fetch_view_definition_script(
    fqns: t.Collection[str], get_ddl_override: t.Optional[str] = None
) -> str:
    # Implementation notes:
    #
    # tl;dr we use GET_DDL() because we can determine what we need to with a single call and it's faster than alternatives
    #
    # "why not INFORMATION_SCHEMA" / "why not SHOW VIEWS"?
    # - view definitions are not reliably available from INFORMATION_SCHEMA, depending on what permissions have been granted
    #   > eg a user may have USAGE and can SELECT from a view, but if they are not the OWNER, INFORMATION_SCHEMA.VIEWS wont show the definition
    # - INFORMATION_SCHEMA is also incredibly slow, even when filtering by TABLE_CATALOG / TABLE_SCHEMA / TABLE_NAME
    # - SHOW VIEWS is much faster than INFORMATION_SCHEMA but is still slightly slower than GET_DDL() and is more complex to use with an arbitrary FQN list
    #
    # GET_DDL() isnt perfect, it does have some usage quirks:
    # - it throws errors rather than returning NULL if there is a problem fetching the definition (eg doesnt exist / access denied)
    # - it operates on a single object at a time
    # - it fails when called on objects in shared databases, because they exist in other Snowflake accounts
    #
    # So, we wrap its usage in an anonymous script block that:
    # - takes a simple list of FQN strings as input
    # - calls GET_DDL() on each one (or a user-specified lookup function for more advanced use cases)
    # - captures and returns errors as part of the resultset, so it doesnt fail for objects that dont exist or otherwise cant be fetched
    #
    # We can get away with a single GET_DDL() call for each object because it will return either CREATE TABLE for tables and CREATE VIEW for views, so we
    # know if the object is a table or a view due to that
    #
    # If it returns an error, the object will be treated as a table, which is fine in terms of tracking upstream dependencies, because get_last_modified_epoch()
    # still works regardless of the object type

    if get_ddl_override:
        get_ddl_call = f"{get_ddl_override}(:obj_name)"
    else:
        get_ddl_call = "get_ddl('VIEW', :obj_name)"

    fqn_literals = [exp.Literal.string(fqn) for fqn in fqns]

    return f"""
begin
    let objects array := array_construct(
        {", ".join(lit.sql(dialect="snowflake") for lit in fqn_literals)}
    );

    let i integer := 0;
    let results array := array_construct();

    while (i < array_size(objects)) do
        let obj_name string := objects[i]::string;

        begin
            let ddl_text string := (select {get_ddl_call});

            results := array_append(results, object_construct(
                'OBJECT_NAME', :obj_name,
                'DEFINITION', :ddl_text,
                'ERROR', null
            ));

        exception
            when other then
                results := array_append(results, object_construct(
                    'OBJECT_NAME', :obj_name,
                    'DEFINITION', null,
                    'ERROR', :sqlerrm
                ));
        end;

        i := i + 1;
    end while;

    let rs resultset := (
        select
            f.value['OBJECT_NAME']::string as fqn,
            f.value['DEFINITION']::string as view_definition,
            f.value['ERROR']::string as error
        from table(flatten(input => :results)) f
        order by 1
    );

    return table(rs);
end;"""
