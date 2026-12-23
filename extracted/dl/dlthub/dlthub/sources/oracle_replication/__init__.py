"""Replicates Oracle tables with LogMiner: an initial snapshot, then committed changes."""

from contextlib import ExitStack, closing
from typing import Callable, Iterator, List, Mapping, Optional, Sequence, Set, Union

try:
    import oracledb  # noqa: F401
except ImportError:
    from dlt.common.exceptions import MissingDependencyException

    from dlthub import version

    raise MissingDependencyException(
        "dlthub oracle_replication source",
        [f"{version.PKG_NAME}[oracle]"],
        "needs python-oracledb and sqlalchemy",
    )

import dlt
from dlt.common import json, logger
from dlt.common.configuration.specs import ConfigSectionContext, ConnectionStringCredentials
from dlt.common.schema.typing import TTableSchemaColumns
from dlt.common.typing import TDataItem
from dlt.extract import DltResource
from dlt.sources.config import with_config

from dlthub.common.license import require_license

from .catalog import check_names_do_not_collide, read_start_scns, read_table_infos
from .exceptions import TableChangedException
from .connection import connect
from .position import ReplicationPosition, initialized_tables, record_position
from .prerequisites import check_prerequisites, read_database_info
from .replication import (
    check_not_in_replication_run,
    check_load_settings,
    mark_init_resource,
    stream_changes,
    table_hints,
)
from .schema_types import TReflectionLevel
from .settings import DEFAULT_REPLICATION_NAME, TARGET_BATCH_SIZE
from .snapshot import TBackend, snapshot_table

LICENSE_SCOPE = "dlthub.sources.oracle_replication"
"""License scope required by `init_replication` and `replication_resource`."""

TTableNames = Union[str, Sequence[str], None]
"""Tables of a replication: a list of names or one name. dlt coerces a configured value to the
first type of the union, so it is flat: `Optional[Union[...]]` builds an inner union, and Python
reuses the first of two equal unions it cached, whatever order another module gave it."""


def _as_list(table_names: Union[str, Sequence[str]]) -> List[str]:
    if not isinstance(table_names, str):
        return list(table_names)
    # dlt resolves a configured list for `Union[str, Sequence[str]]` as its JSON text
    if table_names.lstrip().startswith("["):
        try:
            parsed = json.loads(table_names)
        except ValueError:
            parsed = None
        if isinstance(parsed, list) and all(isinstance(name, str) for name in parsed):
            return parsed
    return [table_names]


def _required_table_names(table_names: TTableNames) -> List[str]:
    if table_names is None:
        raise ValueError(
            "`table_names` is required: pass it, or set it in the `sources.oracle_replication`"
            " section of the config."
        )
    return _as_list(table_names)


def _table_names(
    table_names: TTableNames,
    include_columns: Optional[Mapping[str, Sequence[str]]],
    exclude_columns: Optional[Mapping[str, Sequence[str]]],
    columns: Optional[Mapping[str, TTableSchemaColumns]],
) -> List[str]:
    tables = _required_table_names(table_names)
    check_names_do_not_collide("table", tables)
    for option, mapping in (
        ("include_columns", include_columns),
        ("exclude_columns", exclude_columns),
        ("columns", columns),
    ):
        unknown = [key for key in mapping or () if key not in tables]
        if unknown:
            raise ValueError(f"{option} has keys {unknown} that are not in table_names {tables}.")
    return tables


def _record_on_extract(
    replication_name: str, position: ReplicationPosition, snapshot: bool
) -> Callable[[], None]:
    """Records `position` in the state of the replication `replication_name` when called.

    A `snapshot` position also needs failed jobs to raise and the load not to abort on them,
    so it never loads, or stays, without its rows.
    """

    def record() -> None:
        check_not_in_replication_run(replication_name)
        if snapshot:
            check_load_settings(replication_name, snapshot=True)
        # the replication resource of the same pipeline and schema reads its own resource state
        record_position(dlt.current.resource_state(replication_name), position)

    return record


def _start_position_resource(replication_name: str, position: ReplicationPosition) -> DltResource:
    """A resource without data that records `position` when it is extracted."""
    record = _record_on_extract(replication_name, position, snapshot=False)

    def start_position() -> Iterator[TDataItem]:
        record()
        yield from ()

    return mark_init_resource(
        dlt.resource(start_position, name=f"{replication_name}_start_position"), replication_name
    )


@require_license(scope=LICENSE_SCOPE)
@with_config(
    sections=("sources", "oracle_replication"),
    sections_merge_style=ConfigSectionContext.resource_merge_style,
    section_arg_name="replication_name",
)
def init_replication(
    credentials: ConnectionStringCredentials = dlt.secrets.value,
    schema_name: str = dlt.config.value,
    table_names: TTableNames = dlt.config.value,
    initial_snapshot: bool = False,
    include_columns: Optional[Mapping[str, Sequence[str]]] = None,
    exclude_columns: Optional[Mapping[str, Sequence[str]]] = None,
    columns: Optional[Mapping[str, TTableSchemaColumns]] = None,
    backend: TBackend = "python",
    reflection_level: TReflectionLevel = "full",
    reflect_not_null: bool = False,
    hard_delete: bool = True,
    mining_credentials: Optional[ConnectionStringCredentials] = None,
    replication_name: str = DEFAULT_REPLICATION_NAME,
) -> List[DltResource]:
    """Checks the database and tables, reads the start position and returns resources to run.

    Run the returned resources in their own `pipeline.run` before `replication_resource`: they
    record the start position in the pipeline state, nothing is written to Oracle. With
    `initial_snapshot`, each resource also replaces the rows of its table with the rows the
    table held at the start position. Retry a snapshot that fails to load, never abort it (see
    the README). Use `uninitialized_tables` to run them only for tables without a position.
    `credentials`, `schema_name` and `table_names` are read from the config and secrets section
    `sources.oracle_replication.<replication_name>` or `sources.oracle_replication` when not
    passed.

    Args:
        credentials (ConnectionStringCredentials): User that reads the tables and mines changes,
            in the pluggable database or a non-CDB; a connection string `oracle+oracledb://...`
            is accepted too.
        schema_name (str): Owner of the tables, as stored by Oracle (upper case unless quoted).
        table_names (TTableNames): Tables to replicate, as stored by Oracle; a single name is
            accepted as a string. Required.
        initial_snapshot (bool): Returns `sql_table` resources reading the tables as of the
            start SCN, each replaces the rows of its table and records its position.
        include_columns (Optional[Mapping[str, Sequence[str]]]): Maps tables to the columns to
            replicate; the primary key is always included.
        exclude_columns (Optional[Mapping[str, Sequence[str]]]): Maps tables to columns to leave
            out; LOB, LONG, JSON and object columns must be listed. XMLTYPE columns are
            never replicated and may be listed.
        columns (Optional[Mapping[str, TTableSchemaColumns]]): Maps tables to column hints that
            override the derived ones.
        backend (TBackend): `python` yields rows, `pyarrow` Arrow tables; `NUMBER` without
            precision needs a `columns` hint on `pyarrow`.
        reflection_level (TReflectionLevel): `full_with_precision` keeps text lengths and
            integer sizes.
        reflect_not_null (bool): Creates NOT NULL columns for NOT NULL source columns.
        hard_delete (bool): Deletes rows deleted in the source, `False` keeps them with
            `_dlt_deleted_ts`.
        mining_credentials (Optional[ConnectionStringCredentials]): Common user connected to
            CDB$ROOT, needed to mine a pluggable database of Oracle 19c.
        replication_name (str): Name of the replication whose state records the position, as
            passed to `replication_resource`; also the config section.

    Returns:
        List[DltResource]: The snapshot resources of the tables with `initial_snapshot`, else
            one resource that only records the start position.
    """
    tables = _table_names(table_names, include_columns, exclude_columns, columns)
    with ExitStack() as stack:
        connection = stack.enter_context(closing(connect(credentials)))
        mining = (
            stack.enter_context(closing(connect(mining_credentials)))
            if mining_credentials is not None
            else None
        )
        info = read_database_info(connection)
        warnings = check_prerequisites(
            connection, info, schema_name, tables, mining is not None, mining
        )
        infos = read_table_infos(connection, schema_name, tables, include_columns, exclude_columns)
        hints, table_warnings = table_hints(
            connection, schema_name, infos, columns, reflection_level, reflect_not_null, backend
        )
        warnings.extend(table_warnings)
        start_scn, low_scn = read_start_scns(connection)
        # a DDL after the start SCN is harmless: a snapshot of a table changed after it raises
        # ORA-01466 (SnapshotTooOldException), a metadata-only change keeps the explicit column
        # list right. A DDL before it is visible when the tables are read again.
        reread = read_table_infos(connection, schema_name, tables, include_columns, exclude_columns)
        for before, after in zip(infos, reread):
            if before != after:
                raise TableChangedException(before.name)
    for warning in warnings:
        logger.warning(warning)
    if not initial_snapshot:
        return [
            _start_position_resource(
                replication_name, ReplicationPosition(start_scn, low_scn, tables)
            )
        ]
    return [
        mark_init_resource(
            snapshot_table(
                credentials,
                schema_name,
                table,
                start_scn,
                hints[table.name],
                backend,
                hard_delete,
                on_extract=_record_on_extract(
                    replication_name,
                    ReplicationPosition(start_scn, low_scn, [table.name]),
                    snapshot=True,
                ),
            ),
            replication_name,
        )
        for table in infos
    ]


def _initialized_tables(
    pipeline: dlt.Pipeline, replication_name: str, snapshot_pipeline: Optional[dlt.Pipeline]
) -> Set[str]:
    """Syncs the pipelines with the destination once and returns the initialized tables."""
    for synced in (pipeline, snapshot_pipeline):
        # the conditions under which pipeline.run syncs
        if (
            synced is not None
            and synced.destination
            and synced.config.restore_from_destination
            and not synced.dev_mode
        ):
            synced.sync_destination()
    return initialized_tables(
        pipeline.state,
        replication_name,
        snapshot_pipeline.state if snapshot_pipeline is not None else None,
    )


@with_config(
    sections=("sources", "oracle_replication"),
    sections_merge_style=ConfigSectionContext.resource_merge_style,
    section_arg_name="replication_name",
)
def uninitialized_tables(
    pipeline: dlt.Pipeline,
    table_names: TTableNames = dlt.config.value,
    replication_name: str = DEFAULT_REPLICATION_NAME,
    snapshot_pipeline: Optional[dlt.Pipeline] = None,
) -> List[str]:
    """Returns the tables of `table_names` without a start position that replication accepts.

    Run the resources of `init_replication` for them, so one script works on every run: the
    first run takes all snapshots, later runs none, and a table that is added, or added back
    after it was left out of `table_names`, gets its own snapshot. A table left out of
    `table_names` while the others were replicated loses its start: its old position, which
    replication would reject as stale, does not count, and neither does a position taken before
    the last replicated commit. `table_names` is read from the
    `sources.oracle_replication.<replication_name>` or `sources.oracle_replication` section of
    the config when not passed.

    The state of `pipeline`, and of `snapshot_pipeline` when given, is first synchronized with
    the destination with `sync_destination()`, under the conditions of `pipeline.run`: the
    pipeline has a destination, `restore_from_destination` is on and it is not in `dev_mode`.
    So a machine without the local state of earlier runs sees their positions. Like in
    `pipeline.run`, the sync replaces the local state and schemas when the destination has
    newer ones, and when the dataset does not exist it resets the working folder of the
    pipeline, which deletes its local state and pending load packages.

    Args:
        pipeline (dlt.Pipeline): Pipeline that runs `replication_resource`, and the resources of
            `init_replication` unless `snapshot_pipeline` is given.
        table_names (TTableNames): Tables to replicate; a single name is accepted as a string.
            Required.
        replication_name (str): Name of the replication, as passed to `init_replication`; also
            the config section.
        snapshot_pipeline (Optional[dlt.Pipeline]): Pipeline that runs the resources of
            `init_replication`, if not `pipeline`; its recorded positions count, and the
            replication state of `pipeline` tells if they are stale.

    Returns:
        List[str]: The tables of `table_names` to run `init_replication` for, in their order.
    """
    tables = _required_table_names(table_names)
    initialized = _initialized_tables(pipeline, replication_name, snapshot_pipeline)
    return [table for table in tables if table not in initialized]


@require_license(scope=LICENSE_SCOPE)
@dlt.resource(
    name=lambda args: args.get("replication_name") or DEFAULT_REPLICATION_NAME, standalone=True
)
def replication_resource(
    credentials: ConnectionStringCredentials = dlt.secrets.value,
    schema_name: str = dlt.config.value,
    table_names: TTableNames = dlt.config.value,
    include_columns: Optional[Mapping[str, Sequence[str]]] = None,
    exclude_columns: Optional[Mapping[str, Sequence[str]]] = None,
    columns: Optional[Mapping[str, TTableSchemaColumns]] = None,
    target_batch_size: int = TARGET_BATCH_SIZE,
    backend: TBackend = "python",
    reflection_level: TReflectionLevel = "full",
    reflect_not_null: bool = False,
    hard_delete: bool = True,
    snapshot_pipeline: Optional[dlt.Pipeline] = None,
    mining_credentials: Optional[ConnectionStringCredentials] = None,
    server_time_zone: Optional[str] = None,
    replication_name: str = DEFAULT_REPLICATION_NAME,
) -> Iterator[TDataItem]:
    """Loads the changes of Oracle tables committed since the last run, with LogMiner.

    Changes are merged on the primary key and ordered by `_dlt_scn`, the commit SCN; deletes set
    `_dlt_deleted_ts`. The first run starts from the positions recorded by `init_replication`.
    Each run loads the changes committed before it started; bound a run with
    `add_limit(max_time=...)` and the next run continues. `credentials`, `schema_name` and
    `table_names` are read from the `sources.oracle_replication.<replication_name>` or
    `sources.oracle_replication` section of the config and secrets when not passed.

    Args:
        credentials (ConnectionStringCredentials): User that reads the catalog and mines, in the
            pluggable database or a non-CDB; a connection string `oracle+oracledb://...` is
            accepted too.
        schema_name (str): Owner of the tables, as stored by Oracle.
        table_names (TTableNames): Tables to replicate, each initialized with
            `init_replication`; a single name is accepted as a string. Required.
        include_columns (Optional[Mapping[str, Sequence[str]]]): As in `init_replication`.
        exclude_columns (Optional[Mapping[str, Sequence[str]]]): As in `init_replication`.
        columns (Optional[Mapping[str, TTableSchemaColumns]]): Column hints, used as they are,
            also when they change a loaded type.
        target_batch_size (int): Rows collected before a batch is yielded at a transaction end.
        backend (TBackend): `python` or `pyarrow`, as used for the snapshot.
        reflection_level (TReflectionLevel): As used for the snapshot.
        reflect_not_null (bool): As used for the snapshot.
        hard_delete (bool): Deletes rows deleted in the source, `False` keeps them with
            `_dlt_deleted_ts`.
        snapshot_pipeline (Optional[dlt.Pipeline]): Pipeline that ran the resources of
            `init_replication`, if not this one; its recorded start positions are read on every
            run, and the first run takes the loaded column types from its schema.
        mining_credentials (Optional[ConnectionStringCredentials]): Common user connected to
            CDB$ROOT, to mine a pluggable database of Oracle 19c.
        server_time_zone (Optional[str]): IANA time zone of the database server, e.g.
            `Europe/Berlin`, so commit times are right across daylight saving changes; without
            it the current offset is used.
        replication_name (str): Name of the resource and its state, as passed to
            `init_replication`; one per replicated table set.

    Returns:
        DltResource: The dlt resource that loads the changes of the tables.
    """
    tables = _table_names(table_names, include_columns, exclude_columns, columns)
    yield from stream_changes(
        credentials,
        schema_name,
        tables,
        replication_name,
        include_columns,
        exclude_columns,
        columns,
        target_batch_size,
        backend,
        reflection_level,
        reflect_not_null,
        hard_delete,
        snapshot_pipeline,
        mining_credentials,
        server_time_zone,
    )


__all__ = [
    "init_replication",
    "replication_resource",
    "uninitialized_tables",
]
