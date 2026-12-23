import re
from typing import (
    Any,
    Dict,
    Iterable,
    Iterator,
    List,
    Literal,
    Mapping,
    NamedTuple,
    Optional,
    Pattern,
    Sequence,
    Tuple,
    Union,
)

from dlt.common import logger
from dlt.common.schema.typing import TColumnSchema, TTableSchemaColumns

from .exceptions import (
    UndecodableChangeException,
    UnboundedDecimalException,
    UnsupportedOperationException,
    ValueConversionException,
)
from .miner import DML_OPERATIONS, ChangeRecord
from .schema_types import (
    COLUMN_TYPE_HINTS,
    OracleColumn,
    TReflectionLevel,
    TValueConverter,
    get_value_converter,
    to_dlt_column_type,
    to_timestamp_tz,
)

TDdlKind = Literal[
    "add_column",
    "modify_column",
    "constraint",
    "truncate",
    "partition",
    "destructive",
    "ignored",
    "other",
]

SCN_COLUMN = "_dlt_scn"
"""Column with the commit SCN of a change, orders the changes of a key."""

DELETED_TS_COLUMN = "_dlt_deleted_ts"
"""Column with the commit time of a delete, NULL for inserts and updates."""

# an optionally schema qualified name, each part quoted (may hold spaces and "") or unquoted
_NAME = r'(?:"(?:[^"]|"")+"|[^\s".]+)'
# after a quoted name the next word may follow without a space
_ALTER = r"^\s*ALTER\s+TABLE\s+" + _NAME + r"(?:\s*\.\s*" + _NAME + r")?(?:\s+|(?<=\"))"
_DDL_PATTERNS: Sequence[Tuple[TDdlKind, str]] = (
    ("truncate", r"^\s*TRUNCATE\s+TABLE\b"),
    (
        "partition",
        _ALTER
        + r"(ADD|MODIFY|COALESCE|RENAME|TRUNCATE|DROP|EXCHANGE|MOVE|SPLIT|MERGE)\s+"
        + r"(SUB)?PARTITIONS?\b",
    ),
    ("destructive", r"^\s*(DROP\s+TABLE|RENAME)\b"),
    ("destructive", _ALTER + r"(DROP\s*(COLUMN\b|\()|SET\s+UNUSED\b|RENAME\s+(TO|COLUMN)\b)"),
    (
        "constraint",
        _ALTER
        + r"((ADD|DROP|MODIFY|ENABLE|DISABLE|RENAME)\s+"
        + r"(CONSTRAINT|PRIMARY\s+KEY|UNIQUE|SUPPLEMENTAL)\b|ADD\s*\(\s*CONSTRAINT\b)",
    ),
    ("ignored", _ALTER + r"(ENABLE|DISABLE)\s+(ALL\s+)?TRIGGERS?\b"),
    ("modify_column", _ALTER + r"MODIFY\b"),
    ("add_column", _ALTER + r"ADD\b"),
    (
        "ignored",
        r"^\s*((CREATE|DROP|ALTER)\s+((UNIQUE|BITMAP)\s+)?INDEX\b"
        r"|COMMENT\s+ON\b|(GRANT|REVOKE|ANALYZE|AUDIT|NOAUDIT)\b"
        r"|(CREATE\s+(OR\s+REPLACE\s+)?|DROP\s+|ALTER\s+)TRIGGER\b)",
    ),
)
# partition maintenance that may remove rows, also as a subpartition clause of MODIFY PARTITION
_REMOVES_ROWS = re.compile(
    _ALTER
    + r"(MODIFY\s+(SUB)?PARTITION\s+"
    + _NAME
    + r"\s+)?"
    + r"(COALESCE|TRUNCATE|DROP|EXCHANGE|MOVE|SPLIT|MERGE)\s+(SUB)?PARTITIONS?\b",
    re.IGNORECASE | re.DOTALL,
)
_DDL_KINDS: Sequence[Tuple[TDdlKind, Pattern[str]]] = [
    (kind, re.compile(pattern, re.IGNORECASE | re.DOTALL)) for kind, pattern in _DDL_PATTERNS
]
_LEADING_COMMENTS = re.compile(r"^(\s*(/\*.*?\*/|--[^\n]*(\n|$)))+", re.DOTALL)


class TableInfo(NamedTuple):
    name: str
    columns: Sequence[OracleColumn]
    primary_key: Sequence[str]
    converters: Mapping[str, TValueConverter]


class RowChange(NamedTuple):
    """The last change of one key in a transaction, values as mined text."""

    table: str
    values: Dict[str, Optional[str]]
    commit_scn: int
    deleted_ts: Optional[str]
    xid: str


def classify_ddl(sql: str) -> TDdlKind:
    """Classifies the SQL of a DDL record; unknown statements are `other`, never ignored."""
    statement = _LEADING_COMMENTS.sub("", sql)
    for kind, pattern in _DDL_KINDS:
        if pattern.search(statement):
            return kind
    return "other"


def partition_ddl_removes_rows(sql: str) -> bool:
    """Tells if partition maintenance may remove rows (DROP, TRUNCATE, EXCHANGE, MOVE, ...).

    ADD, MODIFY and RENAME of a partition keep the rows.
    """
    return _REMOVES_ROWS.search(_LEADING_COMMENTS.sub("", sql)) is not None


def make_table_info(
    name: str, columns: Sequence[OracleColumn], primary_key: Sequence[str]
) -> TableInfo:
    if not primary_key:
        raise ValueError(f"table {name} has no primary key")
    missing = [key for key in primary_key if key not in {c.name for c in columns}]
    if missing:
        raise ValueError(f"primary key columns {missing} of table {name} are not in its columns")
    return TableInfo(
        name, list(columns), list(primary_key), {c.name: get_value_converter(c) for c in columns}
    )


def _key(table: TableInfo, values: Mapping[str, Optional[str]]) -> Tuple[Optional[str], ...]:
    return tuple(values[name] for name in table.primary_key)


# how a record changes the row under one key: written, deleted, or left by a key UPDATE
_TChangeKind = Literal["live", "deleted", "vacated"]


def _record_changes(record: ChangeRecord, table: TableInfo) -> List[Tuple[RowChange, _TChangeKind]]:
    values = record.old if record.operation == "DELETE" else record.new
    if all(value is None for value in values.values()):
        # written before DDL on the table, the online catalog cannot decode it; the primary
        # key of a decoded change is never NULL
        raise UndecodableChangeException(table.name, record.scn, record.xid)
    names = [c.name for c in table.columns]

    def change(row: Dict[str, Optional[str]], deleted: bool) -> RowChange:
        deleted_ts = record.commit_ts if deleted else None
        return RowChange(table.name, row, record.commit_scn, deleted_ts, record.xid)

    if record.operation == "INSERT":
        return [(change({n: record.new.get(n) for n in names}, False), "live")]
    if record.operation == "DELETE":
        return [(change({n: record.old.get(n) for n in names}, True), "deleted")]
    # under (ALL) COLUMNS logging the redo of an UPDATE holds the whole new row
    after = {n: record.new.get(n) for n in names}
    old_key = tuple(record.old.get(k) for k in table.primary_key)
    if any(v is not None for v in old_key) and old_key != _key(table, after):
        # the undo is read only for the key: the deleted old row has the values after the
        # update under its old key, so NOT NULL columns are filled
        before = {**after, **dict(zip(table.primary_key, old_key))}
        return [(change(before, True), "vacated"), (change(after, False), "live")]
    return [(change(after, False), "live")]


def transaction_to_changes(
    records: Sequence[ChangeRecord], tables: Mapping[str, TableInfo]
) -> List[RowChange]:
    """Applies the DML records of one transaction in redo order, the last change per key wins.

    One UPDATE of several keys (e.g. `SET id = id + 1`) mines a record per row, in no key order,
    and the redo has no statement boundaries. So the old key a key UPDATE leaves is deleted only
    when no other row wrote that key earlier in the transaction: the live change of the key must
    come from the same ROW_ID, or the key must have none. A missing ROW_ID on either side falls
    back to the last change per key. A DELETE always deletes the key.
    Index-organized tables mine one ROW_ID for all rows and keep the last change per key; a row
    moved to another partition (ENABLE ROW MOVEMENT) mines its later records under a new ROW_ID.
    """
    latest: Dict[Tuple[str, Tuple[Optional[str], ...]], RowChange] = {}
    # the row id of the live (not deleted) change of each key
    live_row_ids: Dict[Tuple[str, Tuple[Optional[str], ...]], Optional[str]] = {}
    for record in records:
        if record.operation not in DML_OPERATIONS:
            continue
        table = tables[record.table]
        for row_change, kind in _record_changes(record, table):
            key = (table.name, _key(table, row_change.values))
            live_row_id = live_row_ids.get(key)
            if (
                kind == "vacated"
                and key in live_row_ids
                and live_row_id is not None
                and record.row_id is not None
                and live_row_id != record.row_id
            ):
                # another row of the same statement moved into the key before this row left it
                continue
            latest.pop(key, None)
            latest[key] = row_change
            if kind == "live":
                live_row_ids[key] = record.row_id
            else:
                live_row_ids.pop(key, None)
    return list(latest.values())


def meta_columns(hard_delete: bool) -> TTableSchemaColumns:
    deleted_ts: TColumnSchema = {
        "name": DELETED_TS_COLUMN,
        "data_type": "timestamp",
        "timezone": True,
    }
    if hard_delete:
        deleted_ts["hard_delete"] = True
    return {
        SCN_COLUMN: {"name": SCN_COLUMN, "data_type": "bigint", "dedup_sort": "desc"},
        DELETED_TS_COLUMN: deleted_ts,
    }


def change_to_row(change: RowChange, table: TableInfo) -> Dict[str, Any]:
    row: Dict[str, Any] = {}
    for name, value in change.values.items():
        if value is None:
            row[name] = None
            continue
        try:
            row[name] = table.converters[name](value)
        except (ValueError, ArithmeticError) as e:
            raise ValueConversionException(
                table.name, name, value, change.xid, change.commit_scn
            ) from e
    row[SCN_COLUMN] = change.commit_scn
    row[DELETED_TS_COLUMN] = (
        None if change.deleted_ts is None else to_timestamp_tz(change.deleted_ts)
    )
    return row


class Batch(NamedTuple):
    changes: List[RowChange]
    last_commit_scn: int


class DdlBoundary(NamedTuple):
    record: ChangeRecord
    kind: TDdlKind
    last_commit_scn: int


def batch_transactions(
    transactions: Iterable[Sequence[ChangeRecord]],
    tables: Mapping[str, TableInfo],
    last_commit_scn: int,
    table_start_scn: Mapping[str, int],
    target_batch_size: int,
    catch_up_scn: Optional[int] = None,
) -> Iterator[Union[Batch, DdlBoundary]]:
    """Batches row changes at transaction ends, skipping commits that were loaded before.

    Oracle may give several transactions the same commit SCN, so a reported position always
    covers every transaction at that SCN: a full batch is cut only when a transaction with a
    higher commit SCN arrives. Only commits at or below the starting `last_commit_scn` are skipped.
    A DDL record of a replicated table yields the changes before it and a `DdlBoundary`.
    `table_start_scn` skips the changes of a table up to its SCN. With `catch_up_scn`, the highest
    of those above `last_commit_scn`, the first batch ends there whatever its size: it holds only
    the tables behind, so the run that yields it records the commit of every table.

    The caller builds the contents query from the catalog read after the end of the mined
    range, so a DDL in the range is already in the columns; changes written before it cannot be
    decoded and raise. At a `DdlBoundary` the caller decides whether the run continues.

    When a transaction raises `UnsupportedOperationException` or `UndecodableChangeException`,
    the changes of the earlier transactions are yielded first, as a `Batch` at the last SCN
    below the commit SCN of the failing transaction, then the exception propagates. A caller
    that closes the generator at that batch (e.g. `add_limit`) does not see the exception in
    this run; the next run mines the failing transaction again and raises it.
    """
    start_scn = last_commit_scn
    changes: List[RowChange] = []
    # commit scn of the last collected transaction and the last distinct scn below it
    current_scn = last_commit_scn
    previous_scn = last_commit_scn
    for records in transactions:
        try:
            commit_scn = records[0].commit_scn
            if commit_scn <= start_scn:
                continue
            if catch_up_scn is not None and commit_scn > catch_up_scn:
                # every commit up to catch_up_scn is seen once a higher one arrives
                yield Batch(changes, max(current_scn, catch_up_scn))
                changes = []
                catch_up_scn = None
            if commit_scn > current_scn:
                if len(changes) >= target_batch_size:
                    yield Batch(changes, current_scn)
                    changes = []
                previous_scn = current_scn
                current_scn = commit_scn
            dml: List[ChangeRecord] = []
            for record in records:
                if record.table not in tables or commit_scn <= table_start_scn[record.table]:
                    continue
                if record.operation == "UNSUPPORTED":
                    raise UnsupportedOperationException(record.table, record.scn, record.xid)
                if record.operation != "DDL":
                    dml.append(record)
                    continue
                kind = classify_ddl(record.sql_redo or "")
                if kind == "truncate" or (
                    kind == "partition" and partition_ddl_removes_rows(record.sql_redo or "")
                ):
                    logger.warning(
                        f"{'TRUNCATE' if kind == 'truncate' else 'Partition maintenance'} of"
                        f" {record.table} at SCN {record.scn} is not replicated: rows it removed"
                        " stay in the destination."
                    )
                elif kind == "partition":
                    logger.info(
                        f"Partition maintenance of {record.table} at SCN {record.scn}:"
                        f" {record.sql_redo}"
                    )
                elif kind != "ignored":
                    # Oracle DDL commits implicitly before and after the statement, so a DDL
                    # record never shares a transaction with DML. Other transactions at the same
                    # SCN may still be unprocessed, so report the last SCN below the DDL's.
                    if changes:
                        yield Batch(changes, previous_scn)
                        changes = []
                    yield DdlBoundary(record, kind, previous_scn)
            changes.extend(transaction_to_changes(dml, tables))
        except (UnsupportedOperationException, UndecodableChangeException):
            # nothing at or above the failing commit SCN is reported as processed
            pending = [c for c in changes if c.commit_scn <= previous_scn]
            if pending or previous_scn > start_scn:
                yield Batch(pending, previous_scn)
            raise
    if len(changes) >= target_batch_size:
        yield Batch(changes, current_scn)
        changes = []
    yield Batch(changes, current_scn)


def table_column_hints(
    table: TableInfo,
    reflection_level: TReflectionLevel = "full",
    reflect_not_null: bool = False,
    columns: Optional[TTableSchemaColumns] = None,
) -> TTableSchemaColumns:
    """Column hints of a replicated table, the same for snapshot and replication.

    Keyed by Oracle column name. Only key columns are NOT NULL unless `reflect_not_null`.
    `columns` override the derived hints.
    """
    hints: TTableSchemaColumns = {}
    for column in table.columns:
        is_key = column.name in table.primary_key
        hint: TColumnSchema = {"name": column.name, **to_dlt_column_type(column, reflection_level)}
        hint["nullable"] = not is_key and not (reflect_not_null and not column.nullable)
        if is_key:
            hint["primary_key"] = True
        hints[column.name] = hint
    for name, user_hint in (columns or {}).items():
        if name not in hints:
            raise ValueError(
                f"`columns` has a hint for {name}, which {table.name} does not have. Valid"
                f" columns are the stored Oracle names, usually upper case: {', '.join(hints)}."
            )
        derived = hints[name]
        if name in table.primary_key and (
            user_hint.get("nullable") is True or user_hint.get("primary_key") is False
        ):
            raise ValueError(
                f"`columns` hint for {name} in {table.name} cannot set `nullable` to True or"
                " `primary_key` to False: key columns stay NOT NULL primary keys."
            )
        if name not in table.primary_key and user_hint.get("primary_key") is True:
            raise ValueError(
                f"`columns` hint for {name} in {table.name} cannot set `primary_key` to True:"
                " the primary key is the Oracle primary key"
                f" ({', '.join(table.primary_key)})."
            )
        if "data_type" in user_hint and user_hint["data_type"] != derived.get("data_type"):
            # the derived precision, scale and timezone belong to the replaced type
            derived = {k: v for k, v in derived.items() if k not in COLUMN_TYPE_HINTS}  # type: ignore[assignment]
        merged: TColumnSchema = {**derived, **user_hint}
        merged["name"] = name
        hints[name] = merged
    return hints


def ensure_bounded_decimals(table_name: str, hints: TTableSchemaColumns) -> None:
    """Raises for decimals without precision, which the pyarrow backend would round.

    A precision without scale gets the destination's default scale.
    """
    for name, hint in hints.items():
        if hint.get("data_type") == "decimal" and hint.get("precision") is None:
            raise UnboundedDecimalException(table_name, name)
