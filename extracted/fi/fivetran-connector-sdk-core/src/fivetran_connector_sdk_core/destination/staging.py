"""Loading rows into a temporary table of a DuckDB connection, with the types of the table they are for.

Every destination stages this way: the connection may be a local file or an attached catalog, but the staging table is always
a local one, which is what holds the text of a row until it is read back as typed values.
"""
import csv
import os
import secrets
import tempfile

from fivetran_connector_sdk_core.cells import null_reason, stage_text
from fivetran_connector_sdk_core.destination.base import quote
from fivetran_connector_sdk_core.log import warn_once

# Stands for NULL in the staged CSV; random, so no value can be mistaken for it.
_NULL = "null-" + secrets.token_urlsafe(16)


def stage(con, table: str, columns: list, types: dict, rows: list) -> str:
    """Loads the rows of `table` (named with its schema) into a temporary table whose columns have the table's types; returns its name. A value that
    the core makes NULL is said so, once for each column."""
    name = "stage_" + secrets.token_hex(4)
    fd, path = tempfile.mkstemp(prefix="fivetran_stage_", suffix=".csv")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
            for row in rows:
                writer.writerow([_cell(row.get(c), types[c], table, c) for c in columns])
        con.execute(f"CREATE TEMP TABLE {name} ({', '.join(quote(c) + ' VARCHAR' for c in columns)})")
        line_limit = max(os.path.getsize(path), 2_000_000) + 1  # DuckDB refuses lines over 2 MB by default
        location = path.replace("'", "''")
        # NEW_LINE: without it DuckDB sniffs the line ending and fails on a carriage return in a value of the first row
        con.execute(f"COPY {name} FROM '{location}' (FORMAT CSV, HEADER false, QUOTE '\"', ESCAPE '\"', "
                    f"NULLSTR '{_NULL}', NEW_LINE '\\n', MAX_LINE_SIZE {line_limit})")
    finally:
        os.unlink(path)
    typed = ", ".join(f"{_cast(c, types[c])} AS {quote(c)}" for c in columns)
    con.execute(f"CREATE TEMP TABLE {name}_typed AS SELECT {typed} FROM {name}")
    con.execute(f"DROP TABLE {name}")
    con.execute(f"ALTER TABLE {name}_typed RENAME TO {name}")
    return name


def _cell(value, kind: str, table: str, column: str) -> str:
    text = stage_text(value, kind)
    if text is None:
        reason = null_reason(value, kind) if value is not None else None
        if reason == "NaN":
            warn_once((table, column, reason), f"column {column} of table {table} has a NaN: the destination keeps no NaN, so it is stored as NULL")
        elif reason:
            warn_once((table, column, reason), f"column {column} of table {table} has a value with {reason} for {kind}: it is stored as NULL")
    return _NULL if text is None else text


def _cast(column: str, kind: str) -> str:
    if kind == "BLOB":
        return f"FROM_BASE64({quote(column)})"
    if kind.startswith("TIMESTAMP"):
        return f"CAST(REPLACE({quote(column)}, 't', 'T') AS {kind})"  # DuckDB wants a capital T between date and time
    return f"CAST({quote(column)} AS {kind})"
