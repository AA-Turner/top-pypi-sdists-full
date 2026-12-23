import re
from typing import Optional, Sequence, Tuple

from dlt.common.exceptions import TerminalException

from dlthub.common.exceptions import DltPlusException


def _quoted(names: Sequence[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


class OracleReplicationException(DltPlusException):
    pass


class PrerequisiteException(OracleReplicationException, TerminalException):
    def __init__(self, problems: Sequence[Tuple[str, str]]) -> None:
        self.problems = list(problems)
        lines = "\n".join(f"- {problem}: run `{fix}`" for problem, fix in self.problems)
        super().__init__(f"Oracle is not ready for replication:\n{lines}")


class NoPrimaryKeyException(OracleReplicationException, TerminalException):
    def __init__(self, table: str) -> None:
        self.table = table
        super().__init__(
            f"Table `{table}` has no primary key. Add one or remove the table from `table_names`."
        )


class LobColumnNotExcludedException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, columns: Sequence[Tuple[str, str]]) -> None:
        self.table = table
        self.columns = list(columns)
        described = ", ".join(f"`{name}` ({data_type})" for name, data_type in self.columns)
        names = [name for name, _ in self.columns]
        super().__init__(
            f"LogMiner cannot read columns {described} of `{table}`. Add them to"
            f" `exclude_columns`: `{{{table!r}: {names!r}}}`"
        )


class TooManyColumnsException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, count: int, limit: int) -> None:
        self.table = table
        super().__init__(
            f"Table `{table}` has {count} replicated columns, at most {limit} are supported."
            " Exclude columns with `exclude_columns`."
        )


class RedoGapException(OracleReplicationException, TerminalException):
    def __init__(self, low_scn: int, oldest_scn: Optional[int]) -> None:
        self.low_scn = low_scn
        self.oldest_scn = oldest_scn
        available = (
            "no redo is available"
            if oldest_scn is None
            else f"the oldest available SCN is `{oldest_scn}`"
        )
        super().__init__(
            f"Redo for SCN `{low_scn}` is no longer available, {available}. Changes in between"
            " are lost. Take new snapshots of all replicated tables: call `init_replication`"
            " with `initial_snapshot=True` and run its resources, each snapshot replaces the"
            " rows of its table; the next run starts from their position."
        )


class IncompleteRedoException(OracleReplicationException, TerminalException):
    def __init__(self, low_scn: int, upto: int, gaps: Sequence[str]) -> None:
        self.low_scn = low_scn
        self.upto = upto
        self.gaps = list(gaps)
        super().__init__(
            f"LogMiner has no redo for {', '.join(self.gaps)} of the mined range from SCN"
            f" `{low_scn}` to `{upto}`, so changes in it would be lost. Check that the archive"
            " destinations hold these logs and Oracle can read them (V$ARCHIVED_LOG), then run"
            " again. If the logs are gone, take new snapshots of all replicated tables: call"
            " `init_replication` with `initial_snapshot=True` and run its resources, each"
            " snapshot replaces the rows of its table; the next run starts from their position."
        )


class SnapshotTooOldException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, scn: int, ora_code: str) -> None:
        self.table = table
        self.scn = scn
        self.ora_code = ora_code
        if ora_code == "ORA-01466":
            reason = "the table definition changed after the snapshot SCN, take the snapshot again."
        else:
            reason = (
                "the undo is gone. Raise the Oracle database parameter UNDO_RETENTION or take"
                " the snapshot again."
            )
        super().__init__(
            f"Snapshot of `{table}` as of SCN `{scn}` failed with `{ora_code}`: {reason}"
        )


class UnsupportedDDLException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, scn: int, sql: str) -> None:
        self.table = table
        self.scn = scn
        super().__init__(
            f"DDL at SCN `{scn}` cannot be replicated: `{sql}`. Take a new snapshot of `{table}`."
        )


class IncompatibleColumnTypeException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, column: str, existing: str, new: str) -> None:
        self.table = table
        self.column = column
        super().__init__(
            f"Column `{column}` of `{table}` is `{new}` in Oracle and may not fit the destination"
            f" column of type `{existing}`. Pass a `columns` hint or take a new snapshot."
        )


class NullInNotNullColumnException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, column: str, xid: str) -> None:
        self.table = table
        self.column = column
        self.xid = xid
        super().__init__(
            f"Transaction `{xid}` sets NULL in column `{column}` of `{table}`, which is NOT NULL in"
            " the destination. Make the destination column nullable, pass a `columns` hint"
            " with `nullable: True`, or take a new snapshot."
        )


class UnsupportedOperationException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, scn: int, xid: str) -> None:
        self.table = table
        self.scn = scn
        self.xid = xid
        super().__init__(
            f"LogMiner cannot decode a change of `{table}` at SCN `{scn}` in transaction `{xid}`."
            " Exclude the column types LogMiner cannot decode with `exclude_columns` or remove"
            f" the table from `table_names`. Look up SCN `{scn}` and XID `{xid}` in"
            " V$LOGMNR_CONTENTS to see the statement."
        )


# date and time text with a signed year (SYYYY) before 1 AD
_YEAR_BC = re.compile(r"-\d{4}-\d\d-\d\d")


class ValueConversionException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, column: str, value: str, xid: Optional[str], scn: int) -> None:
        """A replicated value of transaction `xid` committed at `scn`, or without `xid` a value
        of the snapshot as of `scn`."""
        self.table = table
        self.column = column
        self.value = value
        self.xid = xid
        self.scn = scn
        where = (
            f"in the snapshot as of SCN `{scn}`"
            if xid is None
            else f"in transaction `{xid}` at commit SCN `{scn}`"
        )
        # the converter follows the Oracle type, so no hint can load a year BC
        remedy = (
            f"A year before 1 AD does not fit a Python datetime, exclude `{column}` with"
            " `exclude_columns`."
            if _YEAR_BC.match(str(value))
            else f"Pass a `columns` hint for `{column}` or exclude it with `exclude_columns`."
        )
        super().__init__(
            f"Cannot convert `{value!r}` of column `{column}` of `{table}` {where}. {remedy}"
        )


class UnboundedDecimalException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, column: str) -> None:
        self.table = table
        self.column = column
        super().__init__(
            f"Column `{column}` of `{table}` is NUMBER without precision, which the pyarrow"
            " backend cannot load exactly. Pass a `columns` hint with precision and scale."
        )


class UndecodableChangeException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, scn: int, xid: str, reason: Optional[str] = None) -> None:
        self.table = table
        self.scn = scn
        super().__init__(
            f"A change of `{table}` at SCN `{scn}` in transaction `{xid}` cannot be decoded: "
            + (
                reason
                or "it was written before DDL on the table and mined after it. Take a new"
                f" snapshot of `{table}`. Run the pipeline right before planned DDL to avoid this."
            )
        )


class UnsupportedTableException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, column: str, data_type: str) -> None:
        self.table = table
        super().__init__(
            f"LogMiner cannot decode any change of `{table}` because of column `{column}`"
            f" ({data_type}). Remove the table from `table_names`."
        )


class StartPositionRequiredException(OracleReplicationException, TerminalException):
    def __init__(self, replication_name: str = "oracle_replication") -> None:
        self.replication_name = replication_name
        super().__init__(
            f"Replication `{replication_name}` has no start position for its tables. Run the"
            " resources returned by `init_replication(...)` with the same `replication_name` in"
            " this pipeline first, or pass the pipeline that ran them as `snapshot_pipeline`."
        )


class TableNotInitializedException(OracleReplicationException, TerminalException):
    def __init__(self, tables: Sequence[str]) -> None:
        self.tables = list(tables)
        super().__init__(
            f"Tables {_quoted(self.tables)} were added without `init_replication`. Call it for"
            " them and run the resources it returns before replication."
        )


class TableNotFoundException(OracleReplicationException, TerminalException):
    def __init__(self, schema: str, table: str) -> None:
        self.schema = schema
        self.table = table
        super().__init__(
            f"Table `{schema}.{table}` does not exist or the user cannot see it. Oracle stores"
            " unquoted names in upper case: check the name and grant SELECT on the table."
        )


class TableChangedException(OracleReplicationException):
    def __init__(self, table: str) -> None:
        self.table = table
        super().__init__(
            f"Table `{table}` changed while replication was initialized, so its columns may not"
            " match the start SCN: call init_replication again."
        )


class NameCollisionException(OracleReplicationException, TerminalException):
    def __init__(self, kind: str, first: str, second: str, normalized: str) -> None:
        self.normalized = normalized
        super().__init__(
            f"The {kind} names `{first}` and `{second}` both become `{normalized}` in the"
            f" destination. Rename one, or exclude one of them (`exclude_columns` for columns,"
            " `table_names` for tables)."
        )


class StalePositionException(OracleReplicationException, TerminalException):
    def __init__(self, tables: Sequence[str], start_scn: int, last_commit_scn: int) -> None:
        self.tables = list(tables)
        super().__init__(
            f"The start position of {_quoted(tables)} at SCN `{start_scn}` is older than the"
            f" last replicated commit at SCN `{last_commit_scn}`: a run finished after it was"
            " taken, so their changes in between would not be loaded. Call init_replication again"
            " for these tables and run the resources it returns."
        )


class SnapshotSchemaNotFoundException(OracleReplicationException, TerminalException):
    def __init__(self, pipeline_name: str) -> None:
        self.pipeline_name = pipeline_name
        super().__init__(
            f"Pipeline `{pipeline_name}` that loaded the snapshot has no schema. Run the snapshot"
            " first, or restore its schema with `pipeline.sync_destination()`."
        )


class NotNullColumnGoneException(OracleReplicationException, TerminalException):
    def __init__(self, table: str, columns: Sequence[str]) -> None:
        self.table = table
        self.columns = list(columns)
        super().__init__(
            f"Columns {_quoted(self.columns)} of `{table}` are NOT NULL in the destination but"
            " no longer replicated, so new rows would get NULL. Replicate them again (check"
            " `include_columns` and `exclude_columns`). To stop replicating them, start the"
            " replication over: `dlt pipeline <pipeline_name> drop <replication_name>"
            f" {table}` drops the tables and the state of the replication and the snapshot"
            " resource of the table, then run the resources of"
            " `init_replication(..., initial_snapshot=True)` for the tables"
            " `uninitialized_tables` returns. A new snapshot alone keeps the columns: the table"
            " belongs to the replication resource, which `refresh` does not drop."
        )


class FailedJobsIgnoredException(OracleReplicationException, TerminalException):
    def __init__(self, replication_name: str, snapshot: bool = True) -> None:
        self.replication_name = replication_name
        self.snapshot = snapshot
        if snapshot:
            lost = (
                f"a snapshot of replication `{replication_name}` whose job fails would be skipped"
                " while its start position is loaded, and the rows of its table would never load"
            )
            runs = "the runs of the resources of `init_replication`"
        else:
            lost = (
                f"a change load of replication `{replication_name}` whose job fails would be"
                " skipped while the last replicated commit is loaded, and those changes would"
                " never load"
            )
            runs = "replication runs"
        super().__init__(
            f"`load.raise_on_failed_jobs` is false, so {lost}. Set `raise_on_failed_jobs` to"
            f" true (the default) for {runs}."
        )


class SnapshotAutoAbortException(OracleReplicationException, TerminalException):
    def __init__(self, replication_name: str) -> None:
        self.replication_name = replication_name
        super().__init__(
            "`load.auto_abort_on_terminal_error` is true, so a snapshot of replication"
            f" `{replication_name}` whose load fails would be aborted: dlt truncates the table"
            " when the load starts, and the abort restores the start position from before the"
            " snapshot, so replication would continue on a table without its rows, and"
            " `uninitialized_tables` would not return it. Set `auto_abort_on_terminal_error` to"
            " false (the default) for the runs of the resources of `init_replication`, and retry"
            " a failed snapshot load with the next `pipeline.run` instead of aborting it."
        )


class SnapshotLimitException(OracleReplicationException, TerminalException):
    def __init__(self, table: str) -> None:
        self.table = table
        super().__init__(
            f"`add_limit` on the snapshot of `{table}`: a snapshot records the start position of"
            " the whole table, so a limit would leave rows out that never load, and a limit of 0"
            " replaces the loaded rows with none. Run the resources of `init_replication` without"
            " `add_limit`, and bound the runs of `replication_resource` instead."
        )


class InitInReplicationRunException(OracleReplicationException, TerminalException):
    def __init__(self, replication_name: str) -> None:
        self.replication_name = replication_name
        super().__init__(
            "The resources of `init_replication` and `replication_resource` of replication"
            f" `{replication_name}` run in the same `pipeline.run`. Run the resources of"
            " `init_replication` first, in their own `pipeline.run`, then `replication_resource`."
        )


class SnapshotPipelineStateNotFoundException(OracleReplicationException, TerminalException):
    def __init__(self, pipeline_name: str, replication_name: str) -> None:
        self.pipeline_name = pipeline_name
        self.replication_name = replication_name
        super().__init__(
            f"Pipeline `{pipeline_name}` passed as `snapshot_pipeline` has no start position of"
            f" replication `{replication_name}` in its local state. Restore it from the"
            " destination with `uninitialized_tables(..., snapshot_pipeline=...)`, which calls"
            " `sync_destination()` of both pipelines, or run the resources of `init_replication`"
            f" in `{pipeline_name}` first."
        )
