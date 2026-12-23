import time
from contextlib import ExitStack, closing
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

import dlt
import oracledb
from dlt.common import logger
from dlt.common.configuration import configspec, resolve_configuration
from dlt.common.configuration.container import Container
from dlt.common.configuration.specs import (
    BaseConfiguration,
    ConnectionStringCredentials,
    known_sections,
)
from dlt.common.pipeline import pipeline_state
from dlt.common.schema import Schema
from dlt.common.schema.typing import TTableSchemaColumns, TWriteDispositionConfig
from dlt.common.typing import TDataItem
from dlt.extract import DltResource, DltSource
from dlt.extract.exceptions import CurrentSourceNotAvailable

from .catalog import read_start_scns, read_table_infos, table_warnings
from .connection import connect
from .destination import (
    check_not_null,
    get_destination_schema,
    keep_destination_types,
    not_null_columns,
)
from .exceptions import (
    FailedJobsIgnoredException,
    InitInReplicationRunException,
    PrerequisiteException,
    SnapshotAutoAbortException,
    SnapshotPipelineStateNotFoundException,
    UnsupportedDDLException,
)
from .helpers import (
    DdlBoundary,
    RowChange,
    TableInfo,
    batch_transactions,
    change_to_row,
    ensure_bounded_decimals,
    meta_columns,
    table_column_hints,
)
from .miner import group_transactions
from .mining import check_redo_available, log_files, mine_records, oldest_open_transaction
from .position import (
    LAST_COMMIT_SCN,
    LOW_SCN,
    ReplicationPosition,
    advance_low_scn,
    apply_start_positions,
    catch_up_scn,
    complete_range,
    loaded_scns,
    propose_low_scn,
    record_commit,
    record_table_commit,
    recorded_positions,
)
from .prerequisites import (
    lists_log_files,
    mining_connection_problems,
    read_container,
    read_database_info,
    supplemental_logging_problems,
)
from .schema_types import TReflectionLevel
from .settings import OPEN_TRANSACTION_WARNING_SCNS, REDO_FLUSH_WAIT_SECONDS
from .snapshot import TBackend

MERGE: TWriteDispositionConfig = {"disposition": "merge", "strategy": "delete-insert"}


def handle_ddl(boundary: DdlBoundary) -> None:
    """Stops the run at DROP or RENAME of a replicated table or column, lets other DDL pass.

    The query is built from the catalog read after the end of the mined range, so it already
    has the columns this DDL changed; changes written before the DDL cannot be decoded and raise.
    """
    record = boundary.record
    if boundary.kind == "destructive":
        raise UnsupportedDDLException(record.table, record.scn, record.sql_redo or "")
    logger.info(f"DDL on {record.table} at SCN {record.scn} ({boundary.kind}): {record.sql_redo}")


def batch_items(
    changes: Sequence[RowChange],
    tables: Mapping[str, TableInfo],
    hints: Mapping[str, TTableSchemaColumns],
    backend: TBackend,
) -> List[Tuple[str, TDataItem, TDataItem]]:
    """Items of a batch per table, in the order of its first change: the table name, a hints
    item and its rows or Arrow table."""
    by_table: Dict[str, List[RowChange]] = {}
    for change in changes:
        by_table.setdefault(change.table, []).append(change)
    items: List[Tuple[str, TDataItem, TDataItem]] = []
    for name, table_changes in by_table.items():
        table = tables[name]
        hints_item = dlt.mark.with_hints(
            [],
            dlt.mark.make_hints(
                table_name=name,
                write_disposition=MERGE,
                columns=list(hints[name].values()),
            ),
            create_table_variant=True,
        )
        if backend == "pyarrow":
            # imported here so the python backend never imports pyarrow
            from .arrow_helpers import changes_to_arrow

            data: Any = changes_to_arrow(table_changes, table, hints[name])
        else:
            data = [change_to_row(change, table) for change in table_changes]
        items.append((name, hints_item, dlt.mark.with_table_name(data, name)))
    return items


def table_hints(
    connection: oracledb.Connection,
    schema_name: str,
    tables: Sequence[TableInfo],
    columns: Optional[Mapping[str, TTableSchemaColumns]],
    reflection_level: TReflectionLevel,
    reflect_not_null: bool,
    backend: TBackend,
    destination: Optional[Schema] = None,
) -> Tuple[Dict[str, TTableSchemaColumns], List[str]]:
    """Column hints of the tables, keyed by table, and the warnings about them.

    The hints keep the types of columns loaded to `destination` before. The `pyarrow` backend
    raises for a decimal without precision.
    """
    hints: Dict[str, TTableSchemaColumns] = {}
    warnings: List[str] = []
    for table in tables:
        warnings.extend(table_warnings(connection, schema_name, table.name))
        user_columns = (columns or {}).get(table.name)
        derived = table_column_hints(table, reflection_level, reflect_not_null, user_columns)
        kept, kept_warnings = keep_destination_types(table, derived, user_columns, destination)
        warnings.extend(kept_warnings)
        if backend == "pyarrow":
            ensure_bounded_decimals(table.name, kept)
        hints[table.name] = kept
    return hints, warnings


@configspec
class _LoadSettings(BaseConfiguration):
    """The settings of `LoaderConfiguration` that runs rely on, under its `load` section."""

    raise_on_failed_jobs: bool = True
    auto_abort_on_terminal_error: bool = False


def check_load_settings(replication_name: str, snapshot: bool) -> None:
    """Raises when the load step of the running pipeline could load a run's state without its
    data.

    With `raise_on_failed_jobs` off, a failed job is skipped while the state recorded with it,
    a start position or the last replicated commit, is loaded. With
    `auto_abort_on_terminal_error` on, a failed `snapshot` is aborted after dlt truncated its
    table, and the abort restores the start position from before it. Reads the keys the loader
    reads, also scoped to the pipeline.
    """
    settings = resolve_configuration(_LoadSettings(), sections=(known_sections.LOAD,))
    if not settings.raise_on_failed_jobs:
        raise FailedJobsIgnoredException(replication_name, snapshot)
    if snapshot and settings.auto_abort_on_terminal_error:
        raise SnapshotAutoAbortException(replication_name)


INIT_RESOURCE_ATTR = "_oracle_replication_init"
"""Attribute naming the replication of a resource returned by `init_replication`."""


def mark_init_resource(resource: DltResource, replication_name: str) -> DltResource:
    """Marks `resource` as a resource of `init_replication` for `replication_name`."""
    setattr(resource, INIT_RESOURCE_ATTR, replication_name)
    return resource


def _current_source() -> Optional[DltSource]:
    try:
        return dlt.current.source()
    except CurrentSourceNotAvailable:
        return None


def check_not_in_replication_run(replication_name: str) -> None:
    """Raises when the running extract also runs the replication `replication_name`.

    Called by the resources of `init_replication`: the replication resource is named after its
    replication, a snapshot resource named like it is not one. A position recorded in the run
    that also replicates could be applied after replication read the state, or not at all.
    """
    source = _current_source()
    if source is None:
        return
    resource = source.resources.selected.get(replication_name)
    if resource is not None and getattr(resource, INIT_RESOURCE_ATTR, None) is None:
        raise InitInReplicationRunException(replication_name)


def check_no_init_resources(replication_name: str) -> None:
    """Raises when the running extract also runs resources of `init_replication`."""
    source = _current_source()
    if source is not None and any(
        getattr(resource, INIT_RESOURCE_ATTR, None) == replication_name
        for resource in source.resources.selected.values()
    ):
        raise InitInReplicationRunException(replication_name)


def init_positions(
    replication_name: str, snapshot_pipeline: Optional[dlt.Pipeline]
) -> List[ReplicationPosition]:
    """Positions recorded by the resources of `init_replication` in this pipeline and in
    `snapshot_pipeline`.

    A `snapshot_pipeline` without any position of the replication raises
    `SnapshotPipelineStateNotFoundException`: its local state was not restored, and positions
    it recorded on another machine would be missed.
    """
    state, _ = pipeline_state(Container())
    if snapshot_pipeline is None:
        return recorded_positions([state], replication_name)
    if not recorded_positions([snapshot_pipeline.state], replication_name):
        raise SnapshotPipelineStateNotFoundException(
            snapshot_pipeline.pipeline_name, replication_name
        )
    return recorded_positions([state, snapshot_pipeline.state], replication_name)


def stream_changes(
    credentials: ConnectionStringCredentials,
    schema_name: str,
    table_names: Sequence[str],
    replication_name: str,
    include_columns: Optional[Mapping[str, Sequence[str]]],
    exclude_columns: Optional[Mapping[str, Sequence[str]]],
    columns: Optional[Mapping[str, TTableSchemaColumns]],
    target_batch_size: int,
    backend: TBackend,
    reflection_level: TReflectionLevel,
    reflect_not_null: bool,
    hard_delete: bool,
    snapshot_pipeline: Optional[dlt.Pipeline],
    mining_credentials: Optional[ConnectionStringCredentials],
    server_time_zone: Optional[str],
) -> Iterator[TDataItem]:
    """Yields the changes committed since the last run.

    Applies the positions recorded by `init_replication` resources in this pipeline and in
    `snapshot_pipeline` to the state, reads the run end SCN (`upto`), then mines one LogMiner
    session from `low_scn` to `upto` and yields whole transactions committed after
    `last_commit_scn`, in batches. A batch yields its tables one after another and records each
    before its rows, the last one as `last_commit_scn` for every table; a run stopped inside a
    batch keeps the others in `table_commit_scn`, and the next run catches them up first.
    After the full range, `low_scn` moves to the start of the oldest transaction still open at
    `upto`, or to `upto`; a run stopped early keeps it and the next run skips loaded commits.
    """
    check_no_init_resources(replication_name)
    check_load_settings(replication_name, snapshot=False)
    state = dlt.current.resource_state()
    destination = get_destination_schema(snapshot_pipeline, LAST_COMMIT_SCN not in state)
    positions = init_positions(replication_name, snapshot_pipeline)
    apply_start_positions(state, positions, table_names, replication_name)
    advance_low_scn(state)
    with ExitStack() as stack:
        connection = stack.enter_context(closing(connect(credentials)))
        mining = (
            stack.enter_context(closing(connect(mining_credentials)))
            if mining_credentials is not None
            else connection
        )
        info = read_database_info(connection)
        problems = supplemental_logging_problems(connection, info, schema_name, table_names)
        if mining_credentials is not None:
            problems.extend(mining_connection_problems(info, read_container(mining)))
        if problems:
            raise PrerequisiteException(problems)
        upto, next_low_scn = read_start_scns(connection)
        propose_low_scn(state, upto, next_low_scn)
        # commits up to upto are in the redo before it is mined
        time.sleep(REDO_FLUSH_WAIT_SECONDS)
        infos = read_table_infos(
            connection, schema_name, table_names, include_columns, exclude_columns
        )
        tables: Dict[str, TableInfo] = {table.name: table for table in infos}
        column_hints, warnings = table_hints(
            connection,
            schema_name,
            infos,
            columns,
            reflection_level,
            reflect_not_null,
            backend,
            destination,
        )
        for warning in warnings:
            logger.warning(warning)
        not_null: Dict[str, Set[str]] = {
            name: not_null_columns(hints) for name, hints in column_hints.items()
        }
        hints = {name: {**column_hints[name], **meta_columns(hard_delete)} for name in column_hints}
        low_scn = state[LOW_SCN]
        if upto - low_scn > OPEN_TRANSACTION_WARNING_SCNS:
            oldest = oldest_open_transaction(connection)
            if oldest is not None:
                logger.warning(
                    f"Transaction {oldest[0]} open since {oldest[2]} (SCN {oldest[1]}) holds the"
                    f" mining start at SCN {low_scn}, {upto - low_scn} SCNs behind: every run"
                    " mines the range again until it ends."
                )
        check_redo_available(mining, low_scn)
        on_root = mining_credentials is not None
        records = mine_records(
            mining,
            schema_name,
            {name: [c.name for c in table.columns] for name, table in tables.items()},
            {name: list(table.primary_key) for name, table in tables.items()},
            low_scn,
            upto,
            con_name=info.container if on_root else None,
            server_time_zone=server_time_zone,
            files=(
                (lambda: log_files(mining, low_scn, upto))
                if lists_log_files(info, on_root)
                else None
            ),
            last_commit_scn=state[LAST_COMMIT_SCN],
        )
        with closing(records):
            for event in batch_transactions(
                group_transactions(records),
                tables,
                state[LAST_COMMIT_SCN],
                loaded_scns(state),
                target_batch_size,
                catch_up_scn(state),
            ):
                if isinstance(event, DdlBoundary):
                    handle_ddl(event)
                    record_commit(state, event.last_commit_scn)
                    continue
                for name, columns_not_null in not_null.items():
                    check_not_null([c for c in event.changes if c.table == name], columns_not_null)
                items = batch_items(event.changes, tables, hints, backend)
                if not items:
                    record_commit(state, event.last_commit_scn)
                for i, (name, hints_item, data) in enumerate(items):
                    yield hints_item
                    # recorded before the rows: add_limit closes the generator at the item that
                    # reaches the limit and passes that item on, so a run stopped inside a batch
                    # keeps the tables it loaded and the next run continues with the others
                    if i == len(items) - 1:
                        record_commit(state, event.last_commit_scn)
                    else:
                        record_table_commit(state, name, event.last_commit_scn)
                    yield data
        complete_range(state, next_low_scn)
