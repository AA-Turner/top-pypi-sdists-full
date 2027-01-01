"""A local DuckDB file. Tables are created, widened and, when their key changes, rebuilt; rows are written in batches through
a CSV file that gives them their types."""
import copy
import os
from contextlib import contextmanager

import duckdb

from fivetran_connector_sdk_core.constants import FILE_PATH, FIVETRAN_DELETED, FIVETRAN_SYNCED, LOCK_ERROR, METADATA_TABLE, RESULTS_HINT
from fivetran_connector_sdk_core.destination.base import Destination, quote
from fivetran_connector_sdk_core.destination.staging import stage
from fivetran_connector_sdk_core.destination.table_evolution import check_rows_fit_key, converted, wider
from fivetran_connector_sdk_core.errors import SdkException


class DuckDbDestination(Destination):
    results_hint = RESULTS_HINT
    supports_files = True

    def __init__(self, path: str, schema: str):
        self.path = path
        self.schema = schema
        self.con = None

    @property
    def description(self) -> str:
        return f"destination schema path: {self.path} (schema={self.schema})"

    def open(self) -> None:
        try:
            self.con = duckdb.connect(self.path)
        except duckdb.Error as e:
            raise SdkException(_connection_error(self.path, e)) from e
        try:
            self.con.execute("SET TimeZone = 'UTC'")
            self.con.execute(f"CREATE SCHEMA IF NOT EXISTS {quote(self.schema)}")
        except BaseException:
            self.close()  # it is not open if it cannot be used, and nothing else will close it
            raise

    def in_schema(self, schema: str) -> "DuckDbDestination":
        other = copy.copy(self)
        other.schema = schema
        return other

    @contextmanager
    def transaction(self):
        self.con.begin()
        try:
            yield
            self.con.commit()
        except BaseException:
            self.con.rollback()
            raise

    def naming_strategy(self, wanted: str) -> str:
        """The naming strategy this file was first used with, which is kept for good; `wanted` is stored if there is none."""
        self._create_metadata_table()
        self.con.execute(f"INSERT INTO {METADATA_TABLE} VALUES ('naming_strategy', ?) ON CONFLICT DO NOTHING", [wanted])
        return self.con.execute(f"SELECT value FROM {METADATA_TABLE} WHERE key = 'naming_strategy'").fetchone()[0]

    def deferred_truncates(self) -> str:
        self._create_metadata_table()
        row = self.con.execute(f"SELECT value FROM {METADATA_TABLE} WHERE key = 'deferred_truncates'").fetchone()
        return row[0] if row else ""

    def keep_deferred_truncates(self, text: str) -> None:
        self._create_metadata_table()
        if text:
            self.con.execute(f"INSERT OR REPLACE INTO {METADATA_TABLE} VALUES ('deferred_truncates', ?)", [text])
        else:
            self.con.execute(f"DELETE FROM {METADATA_TABLE} WHERE key = 'deferred_truncates'")

    def _create_metadata_table(self) -> None:
        self.con.execute(f"CREATE TABLE IF NOT EXISTS {METADATA_TABLE} (key VARCHAR PRIMARY KEY, value VARCHAR NOT NULL)")

    def file_path(self, table: str, key_columns: list, key_values: tuple):
        """The `_fivetran_file_path` of the row with this key, if the table and the row have one."""
        if FILE_PATH not in self.columns(table) or not key_columns:
            return None
        where = " AND ".join(f"{quote(k)} = ?" for k in key_columns)
        row = self.con.execute(f"SELECT {quote(FILE_PATH)} FROM {self._table(table)} WHERE {where}", list(key_values)).fetchone()
        return row[0] if row else None

    def rows_with_file_path(self, table: str, path: str) -> int:
        if FILE_PATH not in self.columns(table):
            return 0
        return self.con.execute(f"SELECT count(*) FROM {self._table(table)} WHERE {quote(FILE_PATH)} = ?", [path]).fetchone()[0]

    def close(self) -> None:
        if self.con is not None:
            self.con.close()
            self.con = None

    def _table(self, table: str) -> str:
        return f"{quote(self.schema)}.{quote(table)}"

    def columns(self, table: str) -> dict:
        """The column names of an existing table, in order, with their types (empty if there is no such table)."""
        rows = self.con.execute(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = ? AND table_name = ? "
            "ORDER BY ordinal_position", [self.schema, table]).fetchall()
        return dict(rows)

    def ensure_table(self, table: str, columns: dict, key: list, declared_key: bool = False) -> dict:
        """Creates the table, or adds the columns it lacks and widens an existing column to the type that holds what it
        had and what is coming. A table whose key is declared (`declared_key`) is rebuilt if the key changed or a key column
        had to be widened, and any table with a key is rebuilt if its key changed, because DuckDB cannot alter a key in
        place. A key change the rows cannot satisfy raises. Returns the table's columns."""
        existing = self.columns(table)
        if not existing:
            return self._create_table(table, columns, key)
        current = self.primary_key(table)
        widened_keys = self._evolve_columns(table, existing, columns, current, declared_key)
        self._evolve_key(table, key, current, declared_key, widened_keys)
        return self.columns(table)

    def _create_table(self, table: str, columns: dict, key: list) -> dict:
        if not columns:
            return {}
        self.con.execute(f"CREATE SCHEMA IF NOT EXISTS {quote(self.schema)}")
        definition = ", ".join(f"{quote(name)} {kind}" for name, kind in columns.items())
        primary_key = f", PRIMARY KEY ({', '.join(quote(k) for k in key)})" if key else ""
        self.con.execute(f"CREATE TABLE {self._table(table)} ({definition}{primary_key})")
        return self.columns(table)

    def _evolve_columns(self, table: str, existing: dict, columns: dict, current: list, declared_key: bool) -> dict:
        """Adds the missing columns and widens the others; returns the key columns that need widening by a rebuild."""
        widened_keys = {}
        for name, kind in columns.items():
            if name not in existing:
                self.con.execute(f"ALTER TABLE {self._table(table)} ADD COLUMN {quote(name)} {kind}")
                continue
            old = existing[name]
            target = wider(old, kind)
            if target is None or target == old:
                continue
            if name not in current:
                self.con.execute(f"ALTER TABLE {self._table(table)} ALTER COLUMN {quote(name)} "
                                 f"SET DATA TYPE {target} USING {converted(old, target, name)}")
            elif declared_key:
                widened_keys[name] = target
        return widened_keys

    def _evolve_key(self, table: str, key: list, current: list, declared_key: bool, widened_keys: dict) -> None:
        if not key or not all(k in self.columns(table) for k in key):
            return
        changed = set(current) != set(key)
        if (declared_key and (changed or widened_keys)) or (current and changed):
            self._rebuild(table, widened_keys, key)
        elif not current and self.con.execute(f"SELECT count(*) FROM {self._table(table)}").fetchone()[0] == 0:
            # A table created from its declaration without a key gets it when its first rows arrive. One that already has
            # rows stays without, and `upsert` replaces its rows by deleting and inserting instead of by conflict.
            self.con.execute(f"ALTER TABLE {self._table(table)} ADD PRIMARY KEY ({', '.join(quote(k) for k in key)})")

    def _rebuild(self, table: str, widened: dict, key: list):
        """Copies the rows into a table that has the new key and the widened key columns. Rows that are not unique under
        the new key, or that have no value in a key column, make it fail with a message that says so."""
        existing = self.columns(table)
        check_rows_fit_key(self.con, self._table(table), self.schema, table, key,
                           "Fix the values at the source, or try: `fivetran reset`")
        types = {name: widened.get(name, kind) for name, kind in existing.items()}
        old, new = self._table(table), self._table(table + "__rebuilt")
        self.con.execute(f"DROP TABLE IF EXISTS {new}")
        definition = ", ".join(f"{quote(name)} {kind}" for name, kind in types.items())
        self.con.execute(f"CREATE TABLE {new} ({definition}, PRIMARY KEY ({', '.join(quote(k) for k in key)}))")
        select = ", ".join(converted(existing[n], types[n], n) if types[n] != existing[n] else quote(n) for n in existing)
        self.con.execute(f"INSERT INTO {new} SELECT {select} FROM {old}")
        self.con.execute(f"DROP TABLE {old}")
        self.con.execute(f"ALTER TABLE {new} RENAME TO {quote(table)}")

    def mark_deleted_before(self, table: str, cutoff):
        """Soft-deletes the rows synced before `cutoff`; the table gets its `_fivetran_deleted` column if it has none."""
        if FIVETRAN_DELETED not in self.columns(table):
            self.con.execute(f"ALTER TABLE {self._table(table)} ADD COLUMN {quote(FIVETRAN_DELETED)} BOOLEAN")
        self.con.execute(
            f"UPDATE {self._table(table)} SET {quote(FIVETRAN_DELETED)} = TRUE WHERE {quote(FIVETRAN_SYNCED)} < ?", [cutoff])

    def primary_key(self, table: str) -> list:
        row = self.con.execute(
            "SELECT constraint_column_names FROM duckdb_constraints() "
            "WHERE schema_name = ? AND table_name = ? AND constraint_type = 'PRIMARY KEY'", [self.schema, table]).fetchone()
        return list(row[0]) if row else []

    def upsert(self, table: str, types: dict, key: list, rows: list):
        """Inserts the rows, replacing those with the same key."""
        if not rows:
            return
        columns = list(types)
        staged = stage(self.con, f"{self.schema}.{table}", columns, types, rows)
        names = ", ".join(quote(c) for c in columns)
        target = self._table(table)
        keys = ", ".join(quote(k) for k in key)
        if set(self.primary_key(table)) == set(key):
            replace = ", ".join(f"{quote(c)} = EXCLUDED.{quote(c)}" for c in columns if c not in key)
            self.con.execute(f"INSERT INTO {target} ({names}) SELECT {names} FROM {staged} "
                             f"ON CONFLICT ({keys}) DO UPDATE SET {replace}")
        else:  # a table created without a key (its first rows came later) has nothing to conflict on
            self.con.execute(f"DELETE FROM {target} WHERE ({keys}) IN (SELECT {keys} FROM {staged})")
            self.con.execute(f"INSERT INTO {target} ({names}) SELECT {names} FROM {staged}")
        self.con.execute(f"DROP TABLE {staged}")

    def update(self, table: str, types: dict, key: list, rows: list):
        """Sets the columns each row brings on the row with the same key; a row with no match is ignored."""
        if any(k not in types for k in key):
            return  # the table has no key column to match on
        groups = {}
        for row in rows:
            groups.setdefault(tuple(c for c in types if c in row), []).append(row)
        for columns, group in groups.items():
            if all(c in key for c in columns):
                continue  # rows that bring nothing but their key set nothing
            staged = stage(self.con, f"{self.schema}.{table}", columns, types, group)
            target = self._table(table)
            sets = ", ".join(f"{quote(c)} = s.{quote(c)}" for c in columns if c not in key)
            match = " AND ".join(f"{target}.{quote(k)} = s.{quote(k)}" for k in key)
            self.con.execute(f"UPDATE {target} SET {sets} FROM {staged} s WHERE {match}")
            self.con.execute(f"DROP TABLE {staged}")


def _connection_error(path: str, error: Exception) -> str:
    text = str(error).lower()
    if "could not set lock on file" in text or "conflicting lock is held" in text:
        return LOCK_ERROR
    return f"failed to connect to warehouse database file '{os.path.basename(path)}'. error: {error}"
