from itertools import groupby
from typing import (
    Any,
    Dict,
    Iterable,
    Iterator,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Sequence,
    Tuple,
)

from .exceptions import TooManyColumnsException, UndecodableChangeException
from .settings import MAX_SELECT_EXPRESSIONS

DML_OPERATIONS: Tuple[str, ...] = ("INSERT", "UPDATE", "DELETE")
_RECORD_COLUMNS: Tuple[str, ...] = (
    "OPERATION",
    "TABLE_NAME",
    "TO_CHAR(SCN) AS SCN",
    "TO_CHAR(COMMIT_SCN) AS COMMIT_SCN",
    "RAWTOHEX(XID) AS XID",
    "ROLLBACK",
    "CSF",
    "SQL_REDO",
    # the physical row of a heap table, kept by updates: tells rows of one statement apart
    "ROW_ID",
)
# COMMIT_TIMESTAMP is a DATE in the time zone of the server
_COMMIT_TS = "TO_CHAR(FROM_TZ(CAST(COMMIT_TIMESTAMP AS TIMESTAMP), {zone})) AS COMMIT_TS"
_SERVER_OFFSET = "TO_CHAR(SYSTIMESTAMP, 'TZH:TZM')"


class ChangeRecord(NamedTuple):
    """One change mined from the redo, values as text.

    `new` holds every column after an INSERT or UPDATE, `old` every column before a DELETE and
    the key columns before an UPDATE. `row_id` is the ROWID of the changed row, None in rows
    mined without it.
    """

    operation: str
    table: str
    scn: int
    commit_scn: int
    xid: str
    rollback: bool
    commit_ts: Optional[str]
    sql_redo: Optional[str]
    new: Dict[str, Optional[str]]
    old: Dict[str, Optional[str]]
    row_id: Optional[str] = None


def max_columns(key_count: int = 0) -> int:
    """Columns of a table one query reads: a value per column and the old value of each key."""
    return MAX_SELECT_EXPRESSIONS - len(_RECORD_COLUMNS) - 1 - key_count


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _mine_name(schema: str, table: str, column: str) -> str:
    # MINE_VALUE resolves quoted names, unquoted mixed case names are not found
    quoted = ".".join('"' + part.replace('"', '""') + '"' for part in (schema, table, column))
    return _literal(quoted)


def build_contents_query(
    schema: str,
    columns: Mapping[str, Sequence[str]],
    keys: Mapping[str, Sequence[str]],
    con_name: Optional[str] = None,
    server_time_zone: Optional[str] = None,
    last_commit_scn: Optional[int] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Builds one V$LOGMNR_CONTENTS query for all tables.

    `V<i>` is the `i`-th column of the row's table: the redo value after INSERT and UPDATE, the
    undo value before DELETE. `K<j>` is the undo value of the `j`-th key column of an UPDATE.
    COMMITTED_DATA_ONLY returns whole transactions in commit order, so there is no ORDER BY.
    With `last_commit_scn`, transactions committed at or below it, loaded before, are left out.
    """
    for table, names in columns.items():
        key_count = len(keys.get(table, ()))
        if len(names) > max_columns(key_count):
            raise TooManyColumnsException(table, len(names), max_columns(key_count))
    # the select list is shared: the widest table and the most keys may come from different tables
    most_keys = max((len(keys.get(table, ())) for table in columns), default=0)
    widest = max(columns, key=lambda table: len(columns[table]))
    if len(columns[widest]) > max_columns(most_keys):
        raise TooManyColumnsException(widest, len(columns[widest]), max_columns(most_keys))
    zone = ":server_tz" if server_time_zone else _SERVER_OFFSET
    select = [*_RECORD_COLUMNS, _COMMIT_TS.format(zone=zone)]
    for slot in range(max(len(names) for names in columns.values())):
        cases = " ".join(
            f"WHEN {_literal(table)} THEN CASE OPERATION WHEN 'DELETE' THEN"
            f" DBMS_LOGMNR.MINE_VALUE(UNDO_VALUE, {_mine_name(schema, table, names[slot])}) ELSE"
            f" DBMS_LOGMNR.MINE_VALUE(REDO_VALUE, {_mine_name(schema, table, names[slot])}) END"
            for table, names in columns.items()
            if slot < len(names)
        )
        select.append(f"CASE TABLE_NAME {cases} END AS V{slot}")
    for slot in range(max((len(keys.get(table, ())) for table in columns), default=0)):
        cases = " ".join(
            f"WHEN {_literal(table)} THEN CASE OPERATION WHEN 'UPDATE' THEN"
            f" DBMS_LOGMNR.MINE_VALUE(UNDO_VALUE, {_mine_name(schema, table, key[slot])}) END"
            for table in columns
            for key in [keys.get(table, ())]
            if slot < len(key)
        )
        select.append(f"CASE TABLE_NAME {cases} END AS K{slot}")
    binds: Dict[str, Any] = {"owner": schema}
    for index, table in enumerate(columns):
        binds[f"t{index}"] = table
    tables = ", ".join(f":t{index}" for index in range(len(columns)))
    sql = (
        f"SELECT {', '.join(select)} FROM V$LOGMNR_CONTENTS"
        f" WHERE SEG_OWNER = :owner AND TABLE_NAME IN ({tables})"
        " AND OPERATION IN ('INSERT', 'UPDATE', 'DELETE', 'DDL', 'UNSUPPORTED')"
    )
    if con_name is not None:
        sql += " AND SRC_CON_NAME = :con_name"
        binds["con_name"] = con_name
    if last_commit_scn is not None:
        # DML and DDL records carry their COMMIT_SCN under COMMITTED_DATA_ONLY
        sql += " AND COMMIT_SCN > :last_commit_scn"
        binds["last_commit_scn"] = last_commit_scn
    if server_time_zone:
        binds["server_tz"] = server_time_zone
    return sql, binds


def merge_continuations(rows: Iterable[Dict[str, Any]]) -> Iterator[Dict[str, Any]]:
    """Joins the rows one change is split into and yields the last, complete one.

    `SQL_REDO` over 4000 bytes and rows of tables with more than 255 columns come as several
    rows, all but the last with `CSF = 1`. Every row has the mined values, `SQL_REDO` is split.
    """
    parts: List[str] = []
    last: Optional[Dict[str, Any]] = None
    for row in rows:
        if row.get("CSF") is not None and int(row["CSF"]) == 1:
            parts.append(row["SQL_REDO"] or "")
            last = row
            continue
        if parts:
            row = {**row, "SQL_REDO": "".join(parts) + (row["SQL_REDO"] or "")}
            parts = []
        yield row
    if parts and last is not None:
        raise UndecodableChangeException(
            last["TABLE_NAME"],
            int(last["SCN"]),
            last["XID"],
            "the mined rows end in the middle of it (CSF = 1), its last row is missing.",
        )


def row_to_record(
    row: Mapping[str, Any],
    columns: Mapping[str, Sequence[str]],
    keys: Mapping[str, Sequence[str]],
) -> ChangeRecord:
    table = row["TABLE_NAME"]
    operation = row["OPERATION"]
    values = {name: row.get(f"V{slot}") for slot, name in enumerate(columns[table])}
    new: Dict[str, Optional[str]] = {}
    old: Dict[str, Optional[str]] = {}
    if operation in ("INSERT", "UPDATE"):
        new = values
    if operation == "DELETE":
        old = values
    if operation == "UPDATE":
        old = {key: row.get(f"K{slot}") for slot, key in enumerate(keys.get(table, ()))}
    return ChangeRecord(
        operation=operation,
        table=table,
        scn=int(row["SCN"]),
        commit_scn=int(row["COMMIT_SCN"]),
        xid=row["XID"],
        rollback=int(row["ROLLBACK"]) == 1,
        commit_ts=row["COMMIT_TS"],
        sql_redo=row["SQL_REDO"],
        new=new,
        old=old,
        row_id=row.get("ROW_ID"),
    )


def group_transactions(records: Iterable[ChangeRecord]) -> Iterator[List[ChangeRecord]]:
    """Groups consecutive records of one transaction."""
    for _, transaction in groupby(records, key=lambda r: (r.xid, r.commit_scn)):
        yield list(transaction)
