from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import dlt
import oracledb
from dlt.common.normalizers.naming import NamingConvention
from dlt.common.schema import Schema
from dlt.extract.exceptions import CurrentSourceSchemaNotAvailable

from .exceptions import (
    LobColumnNotExcludedException,
    NameCollisionException,
    NoPrimaryKeyException,
    TableNotFoundException,
    TooManyColumnsException,
    UnsupportedTableException,
)
from .helpers import TableInfo, make_table_info
from .miner import max_columns
from .schema_types import TABLE_UNSUPPORTED_TYPES, OracleColumn, is_supported
from .settings import DEFAULT_REPLICATION_NAME

_COLUMNS_SQL = """
SELECT column_name, data_type, data_precision, data_scale, char_length, data_length, nullable
FROM all_tab_cols
WHERE owner = :owner AND table_name = :table_name
  AND user_generated = 'YES' AND virtual_column = 'NO'
ORDER BY column_id NULLS LAST, internal_column_id"""

# DATA_DEFAULT is a LONG, it is checked in python
_VIRTUAL_COLUMNS_SQL = """
SELECT column_name, data_type, data_type_owner, hidden_column, user_generated, data_default
FROM all_tab_cols
WHERE owner = :owner AND table_name = :table_name AND virtual_column = 'YES'
ORDER BY internal_column_id"""

_NESTED_TABLES_SQL = """
SELECT parent_table_column, table_type_name FROM all_nested_tables
WHERE owner = :owner AND parent_table_name = :table_name"""

_TABLE_KIND_SQL = """
SELECT iot_type, row_movement, partitioned FROM all_tables
WHERE owner = :owner AND table_name = :table_name"""

_PRIMARY_KEY_SQL = """
SELECT cc.column_name
FROM all_constraints c
JOIN all_cons_columns cc ON cc.owner = c.owner AND cc.constraint_name = c.constraint_name
WHERE c.owner = :owner AND c.table_name = :table_name AND c.constraint_type = 'P'
  AND c.status = 'ENABLED'
ORDER BY cc.position"""


def read_columns(connection: oracledb.Connection, schema: str, table: str) -> List[OracleColumn]:
    """Reads the columns in the redo: user columns, invisible ones included, but not virtual or
    system-generated hidden columns."""
    with connection.cursor() as cursor:
        cursor.execute(_COLUMNS_SQL, owner=schema, table_name=table)
        rows = cursor.fetchall()
    columns = []
    for name, data_type, precision, scale, char_length, data_length, nullable in rows:
        length = data_length if data_type == "RAW" else (char_length or None)
        columns.append(OracleColumn(name, data_type, precision, scale, length, nullable == "Y"))
    return columns


def find_unminable_column(
    virtual_columns: Sequence[Tuple[Any, ...]], nested_tables: Sequence[Tuple[Any, ...]]
) -> Optional[Tuple[str, str]]:
    """Returns the name and kind of a column that makes LogMiner return every change of its
    table as UNSUPPORTED: a `PERIOD FOR` or a nested table.

    `virtual_columns` are rows of `_VIRTUAL_COLUMNS_SQL`, `nested_tables` rows of
    `_NESTED_TABLES_SQL`. Function-based indexes and extended statistics add hidden virtual
    columns too, their default is an expression, while the hidden column of a period holds a
    number.
    """
    for name, data_type, _, hidden, user_generated, default in virtual_columns:
        if (
            hidden == "YES"
            and user_generated == "NO"
            and data_type == "NUMBER"
            and (default or "").strip().isdigit()
        ):
            return name, "PERIOD FOR temporal validity"
    # the dictionary names nested tables, an XMLTYPE column is virtual with a type owner too
    for column, type_name in nested_tables:
        return column, f"nested table of type {type_name}"
    return None


def xmltype_columns(virtual_columns: Sequence[Tuple[Any, ...]]) -> List[str]:
    """Returns the XMLTYPE columns among the rows of `_VIRTUAL_COLUMNS_SQL`: binary XMLTYPE is a
    virtual column over a hidden LOB, so it is not replicated."""
    return [
        name
        for name, data_type, _, _, user_generated, _ in virtual_columns
        if data_type == "XMLTYPE" and user_generated == "YES"
    ]


def read_primary_key(connection: oracledb.Connection, schema: str, table: str) -> List[str]:
    with connection.cursor() as cursor:
        cursor.execute(_PRIMARY_KEY_SQL, owner=schema, table_name=table)
        return [row[0] for row in cursor.fetchall()]


def destination_naming() -> NamingConvention:
    """The naming convention of the schema being extracted, in a run.

    Outside a run, as in `init_replication`, the naming convention of a new schema, which follows
    the `schema.naming` config and the naming of the destination when its capabilities are set.
    """
    try:
        return dlt.current.source_schema().naming
    except CurrentSourceSchemaNotAvailable:
        return Schema(DEFAULT_REPLICATION_NAME).naming


def check_names_do_not_collide(kind: str, names: Sequence[str]) -> None:
    """Raises when two names become the same identifier in the destination."""
    naming = destination_naming()
    seen: Dict[str, str] = {}
    for name in names:
        normalized = naming.normalize_identifier(name)
        if normalized in seen:
            raise NameCollisionException(kind, seen[normalized], name, normalized)
        seen[normalized] = name


def read_table_info(
    connection: oracledb.Connection,
    schema: str,
    table: str,
    include_columns: Optional[Sequence[str]] = None,
    exclude_columns: Optional[Sequence[str]] = None,
) -> TableInfo:
    """Reads and checks a replicated table; `include_columns` always keep the primary key."""
    columns = read_columns(connection, schema, table)
    if not columns:
        raise TableNotFoundException(schema, table)
    for column in columns:
        if column.data_type in TABLE_UNSUPPORTED_TYPES:
            raise UnsupportedTableException(table, column.name, column.data_type)
    with connection.cursor() as cursor:
        cursor.execute(_VIRTUAL_COLUMNS_SQL, owner=schema, table_name=table)
        virtual_columns = cursor.fetchall()
        cursor.execute(_NESTED_TABLES_SQL, owner=schema, table_name=table)
        nested_tables = cursor.fetchall()
    unminable = find_unminable_column(virtual_columns, nested_tables)
    if unminable is not None:
        raise UnsupportedTableException(table, *unminable)
    primary_key = read_primary_key(connection, schema, table)
    if not primary_key:
        raise NoPrimaryKeyException(table)
    # skipped with a warning by table_warnings
    skipped = xmltype_columns(virtual_columns)
    known = {c.name for c in columns}
    for option, names in (
        ("include_columns", include_columns),
        ("exclude_columns", exclude_columns),
    ):
        # excluding a skipped XMLTYPE column changes nothing, so it is accepted
        allowed = known | set(skipped) if option == "exclude_columns" else known
        unknown = [name for name in names or () if name not in allowed]
        if unknown:
            raise ValueError(
                f"{option} of {table} name unknown columns {unknown}. Oracle stores unquoted"
                f" names in upper case, use one of {sorted(known)}."
            )
    excluded_keys = [name for name in exclude_columns or () if name in primary_key]
    if excluded_keys:
        raise ValueError(
            f"Primary key columns {excluded_keys} of {table} cannot be excluded: remove them"
            " from exclude_columns."
        )
    if include_columns is not None:
        columns = [c for c in columns if c.name in include_columns or c.name in primary_key]
    columns = [c for c in columns if c.name not in (exclude_columns or ())]
    unsupported = [(c.name, c.data_type) for c in columns if not is_supported(c)]
    if unsupported:
        raise LobColumnNotExcludedException(table, unsupported)
    if len(columns) > max_columns(len(primary_key)):
        raise TooManyColumnsException(table, len(columns), max_columns(len(primary_key)))
    check_names_do_not_collide("column", [c.name for c in columns])
    return make_table_info(table, columns, primary_key)


def read_table_infos(
    connection: oracledb.Connection,
    schema: str,
    tables: Sequence[str],
    include_columns: Optional[Mapping[str, Sequence[str]]] = None,
    exclude_columns: Optional[Mapping[str, Sequence[str]]] = None,
) -> List[TableInfo]:
    """Reads and checks the replicated tables with `read_table_info`, in the order of `tables`."""
    return [
        read_table_info(
            connection,
            schema,
            table,
            (include_columns or {}).get(table),
            (exclude_columns or {}).get(table),
        )
        for table in tables
    ]


def read_start_scns(connection: oracledb.Connection) -> Tuple[int, int]:
    """Returns the snapshot SCN and the SCN from which mining must start.

    CURRENT_SCN is read before and after the open transactions. A transaction that commits after
    the snapshot was open at the second read (covered by its start SCN) or began after the first
    read (covered by that SCN), so the minimum of both is a safe low SCN.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT TO_CHAR(current_scn) FROM v$database")
        scn_before = int(cursor.fetchone()[0])
        cursor.execute("SELECT TO_CHAR(MIN(start_scn)) FROM v$transaction")
        oldest = cursor.fetchone()[0]
        cursor.execute("SELECT TO_CHAR(current_scn) FROM v$database")
        start_scn = int(cursor.fetchone()[0])
    return start_scn, min(int(oldest), scn_before) if oldest else scn_before


def table_warnings(connection: oracledb.Connection, schema: str, table: str) -> List[str]:
    """Warns about skipped XMLTYPE columns and about tables whose multi-row primary key updates
    may load wrong rows (README)."""
    with connection.cursor() as cursor:
        cursor.execute(_VIRTUAL_COLUMNS_SQL, owner=schema, table_name=table)
        skipped = xmltype_columns(cursor.fetchall())
        cursor.execute(_TABLE_KIND_SQL, owner=schema, table_name=table)
        row = cursor.fetchone()
    warnings: List[str] = []
    if skipped:
        warnings.append(
            f"{schema}.{table} has XMLTYPE columns {skipped}: they are not replicated, the other"
            " columns are."
        )
    if row is None:
        return warnings
    iot_type, row_movement, partitioned = row
    if iot_type == "IOT":
        warnings.append(
            f"{schema}.{table} is index-organized: LogMiner gives all its rows one ROW_ID, so an"
            " UPDATE that changes the primary key of several rows at once can lose rows in the"
            " destination."
        )
    # row movement moves rows between partitions, so only a partitioned table is affected
    if row_movement == "ENABLED" and partitioned == "YES":
        warnings.append(
            f"{schema}.{table} has ROW MOVEMENT enabled: a transaction that moves a row to another"
            " partition and then changes its primary key again can leave the key in between in"
            " the destination."
        )
    return warnings
