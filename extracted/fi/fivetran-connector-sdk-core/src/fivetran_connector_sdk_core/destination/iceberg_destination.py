"""An Iceberg REST catalog: the tables of a sync are Iceberg tables in the catalog's namespaces, written through DuckDB's `iceberg`
extension.

The runner decides what a table looks like and what is written to it, the same for every destination. Iceberg differs from a local
DuckDB file in ways this module makes up for:

- A catalog commit ends a transaction, so a schema change cannot sit inside the one that writes the rows. Schema changes are made at
  once, each its own commit; the rows (merges, updates and soft deletes) wait until the transaction ends and are written together,
  which on a catalog that commits several tables at once (Polaris does) is all or nothing. A flush that fails is taken back as far
  as Iceberg allows: the tables it made are dropped and the columns it added are dropped again (`_undo`), as DuckDB's rollback
  does. A column it widened stays, because Iceberg cannot narrow one; every row it holds is whole. A change leaves a table holding
  what it did before, and the next flush makes it again.
- There is no primary key constraint: the key columns are created required and named as the table's identifier fields, which
  DuckDB neither writes nor reports, so both go through the catalog's own API (`iceberg_catalog.py`), and are written again after
  every schema change, because DuckDB drops them.
- Only a few type changes are made in place (see `is_in_place`); any other rewrites the table into a new one, which is also how a
  changed key is applied.
- It has no SMALLINT and no JSON: they are stored as INTEGER and VARCHAR, and are those types for every later purpose; nothing
  remembers that a column was asked for as one of them.
- The naming strategy is a property of the namespace, so a sync from another machine finds it where the tables are. So are the
  deferred truncates a failed sync left for the next one.
- It keeps no files: a source that uploads one is refused.
"""
import re
import time
from contextlib import contextmanager
from typing import Dict, List, Optional, Tuple, Union
from urllib.parse import unquote

import duckdb

from fivetran_connector_sdk_core.constants import DECIMAL_PATTERN, FIVETRAN_DELETED, FIVETRAN_SYNCED
from fivetran_connector_sdk_core.destination import Destination
from fivetran_connector_sdk_core.destination.base import quote
from fivetran_connector_sdk_core.destination.destination_config import DELEGATION, CatalogSettings, IcebergSettings, StorageSettings
from fivetran_connector_sdk_core.destination.iceberg_catalog import IcebergCatalog, damaged_table_message
from fivetran_connector_sdk_core.destination.staging import stage
from fivetran_connector_sdk_core.destination.table_evolution import check_rows_fit_key, converted, wider
from fivetran_connector_sdk_core.errors import SdkException

CATALOG = "iceberg_catalog"
CATALOG_SECRET = "fivetran_iceberg_catalog"
STORAGE_SECRET = "fivetran_iceberg_storage"
NAMING_STRATEGY_PROPERTY = "fivetran.naming_strategy"
DEFERRED_TRUNCATES_PROPERTY = "fivetran.deferred_truncates"
# Followed by the time the rebuild started, so that every copy has a name, and so a storage location, of its own: once renamed into
# place a table keeps the location of its copy, and a catalog like Polaris refuses to create another table there.
REBUILD_SUFFIX = "__fivetran_rebuild_"

# What Iceberg stores for the types it has no column for
_STORED = {"SMALLINT": "INTEGER", "JSON": "VARCHAR"}
_REBUILD_COPY = re.compile(re.escape(REBUILD_SUFFIX) + r"\d+$")
_IN_PLACE = {("INTEGER", "BIGINT"), ("FLOAT", "DOUBLE")}
# Iceberg forbids these as identifier fields (a float is compared by value, and NaN and -0.0 make that unreliable): such a key
# column is still created required, so it is still a key; it is only left out of the identifier fields.
_NOT_IDENTIFIERS = ("FLOAT", "DOUBLE")


def stored_type(kind: str) -> str:
    """The type Iceberg stores a column of this type as."""
    return _STORED.get(kind, kind)


def is_in_place(old: str, new: str) -> bool:
    """Whether Iceberg changes a column from `old` to `new` without the table being rewritten. A decimal may only grow in precision:
    its scale fixes where the point sits in what is stored, so changing it would reinterpret every value already written."""
    if (old, new) in _IN_PLACE:
        return True
    a, b = DECIMAL_PATTERN.fullmatch(old), DECIMAL_PATTERN.fullmatch(new)
    return bool(a and b and a[2] == b[2] and int(b[1]) >= int(a[1]))


def can_be_identifier(kind: str) -> bool:
    return kind not in _NOT_IDENTIFIERS


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class _Session:
    """What a destination and the ones made from it with `in_schema` share."""

    def __init__(self):
        self.con = None
        self.catalog: Optional[IcebergCatalog] = None
        # The data statements waiting for the end of the transaction, with the staged table each reads; None outside one.
        self.queue: Optional[List[Tuple[str, Optional[str]]]] = None
        self.namespaces: set = set()  # the namespaces known to exist
        self.written: set = set()  # the namespaces whose tables this sync wrote to, for the hint at its end
        self.keys: Dict[Tuple[str, str], list] = {}  # the key of each table, as the catalog records it
        # What undoes the schema changes of the transaction that is running (a table it made, a column it added); None outside one.
        self.undo: Optional[list] = None


class IcebergDestination(Destination):
    supports_files = False
    _table_options = " WITH ('format-version' = '2')"

    def __init__(self, settings: IcebergSettings, schema: Optional[str] = None, session: Optional[_Session] = None):
        self.settings = settings
        self.schema = schema or settings.catalog.namespace
        self._session = session or _Session()

    @property
    def description(self) -> str:
        catalog = self.settings.catalog
        return f"destination schema path: {catalog.uri} (warehouse={catalog.warehouse}, schema={self.schema})"

    @property
    def results_hint(self) -> str:
        catalog = self.settings.catalog
        namespaces = sorted(self._session.written) or [self.schema]  # a table with a schema of its own is in a namespace of its own
        where = f"namespace {namespaces[0]}" if len(namespaces) == 1 else f"namespaces {', '.join(namespaces)}"
        return (f"results are in the Iceberg catalog at {catalog.uri}: warehouse {catalog.warehouse}, {where}. "
                f"To read them in DuckDB, with the iceberg extension and a secret for this catalog: "
                f"ATTACH {literal(catalog.warehouse)} AS lake (TYPE ICEBERG, ENDPOINT {literal(catalog.uri)}); "
                f"SELECT * FROM lake.{quote(namespaces[0])}.<table>")

    # -- lifecycle

    def open(self) -> None:
        con = duckdb.connect()
        try:
            con.execute("SET TimeZone = 'UTC'")
            self._load_extensions(con)
            self._attach(con)
            try:
                con.execute(f"CREATE SCHEMA IF NOT EXISTS {quote(CATALOG)}.{quote(self.schema)}")
            except duckdb.Error as e:
                raise SdkException(f"could not create namespace {self.schema} in the Iceberg catalog: {self._redacted(str(e))}") from None  # the cause holds the unredacted text
        except BaseException:
            con.close()
            raise
        self._session.con = con
        self._session.catalog = self._new_catalog()
        self._session.namespaces.add(self.schema)

    @staticmethod
    def _load_extensions(con) -> None:
        for extension in ("iceberg", "httpfs"):
            try:
                con.execute(f"INSTALL {extension}")
                con.execute(f"LOAD {extension}")
            except duckdb.Error as e:
                raise SdkException(f"could not load DuckDB's {extension} extension, which writing to an Iceberg catalog needs "
                                   f"(DuckDB downloads it the first time it is used): {e}") from e

    def _attach(self, con) -> None:
        catalog, storage = self.settings.catalog, self.settings.storage
        if storage is not None:
            try:
                con.execute(_storage_secret(storage))
            except duckdb.Error as e:
                raise SdkException(f"could not set up the credentials of the storage ({storage.provider}): "
                                   f"{self._redacted(str(e))}") from None  # the cause holds the unredacted text
        try:
            con.execute(_catalog_secret(catalog))
            region = f", DEFAULT_REGION {literal(catalog.default_region)}" if catalog.default_region is not None else ""
            con.execute(f"ATTACH {literal(catalog.warehouse)} AS {quote(CATALOG)} (TYPE ICEBERG, SECRET {CATALOG_SECRET}, "
                        f"ENDPOINT {literal(catalog.uri)}, ACCESS_DELEGATION_MODE {literal(catalog.access_delegation_mode)}{region})")
        except duckdb.Error as e:
            raise SdkException(self._connect_error(self._redacted(str(e)))) from None  # the cause holds the unredacted text

    def _connect_error(self, detail: str) -> str:
        """Why the catalog could not be reached. A catalog that answers 401 or 404 says nothing about which setting is wrong, so this
        names them: 401 is the login, and 404 is the warehouse, or a uri that is not the catalog's own address (a catalog may keep itself
        under a path, and a uri without it gets a 404 for everything)."""
        catalog = self.settings.catalog
        if re.search(r"_401\b", detail):
            login = "token" if catalog.token is not None else "client_id, client_secret and scope"
            return f"could not log in to the Iceberg catalog at {catalog.uri} (401): check {login} in destination.json. {detail}"
        if re.search(r"_404\b", detail):
            return (f"the Iceberg catalog at {catalog.uri} answered 404: it has no warehouse '{catalog.warehouse}', or the uri is not "
                    f"the address of the catalog: check warehouse and uri in destination.json. {detail}")
        return f"could not connect to the Iceberg catalog at {catalog.uri}: {detail}"

    @contextmanager
    def _reaching_storage(self):
        """What reads or writes the storage: an input or output error in it says which settings to check (`_storage_error`)."""
        try:
            yield
        except duckdb.IOException as e:
            said = self._storage_error(e)
            if said is e:
                raise
            raise said from None  # the cause holds the unredacted text

    def _storage_error(self, e: duckdb.IOException) -> Union[SdkException, duckdb.IOException]:
        """What a failed write to the storage says. DuckDB's own text names a URL and an HTTP code, not the setting to change, so this
        names them. An error that mentions the catalog's own address is the catalog's, and is left as it is."""
        detail = self._redacted(str(e))
        catalog, storage = self.settings.catalog, self.settings.storage
        damaged = re.search(r"HTTP 503 for HTTP GET to '[^']*/tables/([^/'?]+)'", detail)
        if damaged and catalog.uri in detail:
            return SdkException(damaged_table_message(unquote(damaged.group(1))))
        if catalog.uri in detail:
            return e
        if storage is None:
            return SdkException(f"could not reach the storage the catalog points to. The catalog gave the credentials for "
                                f"it: check that it does for this warehouse ({DELEGATION}) and s3.region in destination.json. {detail}")
        where = f" at {storage.endpoint}" if storage.endpoint else ""
        keys = ("s3.access-key-id, s3.secret-access-key" if storage.provider == "static" else "s3.profile-name and the AWS credentials of this machine")
        return SdkException(f"could not reach the storage{where}: check s3.endpoint, {keys} and s3.region in destination.json. {detail}")

    def _new_catalog(self) -> IcebergCatalog:
        return IcebergCatalog(self.settings.catalog)

    def _redacted(self, text: str) -> str:
        for secret in self.settings.secrets():
            text = text.replace(secret, "***")
        return text

    def close(self) -> None:
        session = self._session
        if session.con is not None:
            session.con.close()
            session.con = None
        if session.catalog is not None:
            session.catalog.close()
            session.catalog = None

    def in_schema(self, schema: str) -> "IcebergDestination":
        return type(self)(self.settings, schema, self._session)

    def naming_strategy(self, wanted: str) -> str:
        """Kept in a property of the default namespace, so a sync from another machine finds it where the tables are. The first sync
        sets it and uses what the catalog holds after that; a catalog has no way to set a property only if there is none, so two first
        syncs at the very same moment can still disagree."""
        catalog, namespace = self._session.catalog, self.settings.catalog.namespace
        try:
            stored = catalog.namespace_property(namespace, NAMING_STRATEGY_PROPERTY)
            if stored is None:
                catalog.set_namespace_property(namespace, NAMING_STRATEGY_PROPERTY, wanted)
                stored = catalog.namespace_property(namespace, NAMING_STRATEGY_PROPERTY)
        except SdkException as e:
            raise SdkException(f"{e} (the naming strategy of a sync is kept as the property {NAMING_STRATEGY_PROPERTY} of the "
                               f"default namespace, so a catalog that cannot hold it cannot be written to)") from e
        return stored

    def deferred_truncates(self) -> str:
        """Kept in a property of the default namespace, as the naming strategy is."""
        return self._session.catalog.namespace_property(self.settings.catalog.namespace, DEFERRED_TRUNCATES_PROPERTY) or ""

    def keep_deferred_truncates(self, text: str) -> None:
        self._session.catalog.set_namespace_property(self.settings.catalog.namespace, DEFERRED_TRUNCATES_PROPERTY, text or None)

    # -- tables

    def columns(self, table: str) -> dict:
        return self._stored_columns(table)

    def ensure_table(self, table: str, columns: dict, key: list, declared_key: bool = False) -> dict:
        self._check_ascii(table)
        self._check_not_a_rebuild_copy(table)
        self._session.written.add(self.schema)
        wanted = {name: stored_type(kind) for name, kind in columns.items()}
        existing = self._stored_columns(table)
        if not existing:
            return self._create_if_wanted(table, wanted, key)
        current = self._stored_key(table)
        added = {name: kind for name, kind in wanted.items() if name not in existing}
        promoted, rewritten, widened_keys = self._plan_widening(existing, wanted, current, declared_key)
        for name, kind in added.items():
            self._note_added(table, name)
            self._execute(f"ALTER TABLE {self._table(table)} ADD COLUMN {quote(name)} {kind}")
        for name, target in promoted.items():
            self._execute(f"ALTER TABLE {self._table(table)} ALTER COLUMN {quote(name)} TYPE {target}")
        keyed = bool(key) and all(k in existing or k in added for k in key)
        new_key = self._needs_new_key(table, key, current, declared_key, widened_keys, keyed)
        if new_key or rewritten:
            self._rebuild(table, {**rewritten, **widened_keys}, key if new_key else current)
        elif added or promoted:
            self._stamp(table)
        return self.columns(table)

    def _create_if_wanted(self, table: str, wanted: dict, key: list) -> dict:
        if not wanted:
            return {}
        self._create(table, wanted, key)
        return self.columns(table)

    def _needs_new_key(self, table: str, key: list, current: list, declared_key: bool, widened_keys: dict, keyed: bool) -> bool:
        if not keyed:
            return False
        changed = set(current) != set(key)
        if declared_key and (changed or widened_keys):
            return True
        if current:
            return changed
        # A table made without a key (a declared one whose rows came later) gets it while it is empty; one that has rows stays
        # without, and its rows are still merged on the key the runner gives.
        return self._is_empty(table)

    @staticmethod
    def _plan_widening(existing: dict, wanted: dict, current: list, declared_key: bool) -> tuple:
        """Splits the columns that must change type into those Iceberg promotes in place, those a rebuild rewrites, and the key
        columns (widened only when the key is declared, and by a rebuild)."""
        promoted, rewritten, widened_keys = {}, {}, {}
        for name, kind in wanted.items():
            if name not in existing:
                continue
            old = existing[name]
            target = wider(old, kind)
            if target is None or target == old:
                continue
            if name not in current:
                (promoted if is_in_place(old, target) else rewritten)[name] = target
            elif declared_key:
                widened_keys[name] = target
        return promoted, rewritten, widened_keys

    def mark_deleted_before(self, table: str, cutoff) -> None:
        if FIVETRAN_DELETED not in self._stored_columns(table):
            self._note_added(table, FIVETRAN_DELETED)
            self._execute(f"ALTER TABLE {self._table(table)} ADD COLUMN {quote(FIVETRAN_DELETED)} BOOLEAN")
            self._stamp(table)
        self._write(f"UPDATE {self._table(table)} SET {quote(FIVETRAN_DELETED)} = TRUE "
                    f"WHERE {quote(FIVETRAN_SYNCED)} < TIMESTAMPTZ '{cutoff.isoformat()}'", None)

    def upsert(self, table: str, types: dict, key: list, rows: list) -> None:
        if not rows:
            return
        columns = list(types)
        staged = stage(self._session.con, f"{self.schema}.{table}", columns, types, rows)
        self._check_unique(staged, key)
        names = ", ".join(quote(c) for c in columns)
        values = ", ".join(f"s.{quote(c)}" for c in columns)
        sets = ", ".join(f"{quote(c)} = s.{quote(c)}" for c in columns if c not in key)
        matched = f"WHEN MATCHED THEN UPDATE SET {sets} " if sets else ""
        self._write(f"MERGE INTO {self._table(table)} AS t USING {staged} AS s ON {self._match(key)} {matched}"
                    f"WHEN NOT MATCHED THEN INSERT ({names}) VALUES ({values})", staged)

    def update(self, table: str, types: dict, key: list, rows: list) -> None:
        if any(k not in types for k in key):
            return  # the table has no key column to match on
        groups = {}
        for row in rows:
            groups.setdefault(tuple(c for c in types if c in row), []).append(row)
        for columns, group in groups.items():
            if all(c in key for c in columns):
                continue  # rows that bring nothing but their key set nothing
            staged = stage(self._session.con, f"{self.schema}.{table}", columns, types, group)
            sets = ", ".join(f"{quote(c)} = s.{quote(c)}" for c in columns if c not in key)
            self._write(f"MERGE INTO {self._table(table)} AS t USING {staged} AS s ON {self._match(key)} "
                        f"WHEN MATCHED THEN UPDATE SET {sets}", staged)

    @contextmanager
    def transaction(self):
        session = self._session
        session.queue = queued = []
        session.undo = undo = []
        try:
            yield
            self._commit(queued)
        except BaseException:
            self._undo(undo)
            raise
        finally:
            session.queue = None
            session.undo = None
            for _, staged in queued:
                if staged is not None:
                    session.con.execute(f"DROP TABLE IF EXISTS {staged}")

    def _commit(self, queued: list) -> None:
        if not queued:
            return
        con = self._session.con
        con.begin()
        try:
            with self._reaching_storage():
                for sql, _ in queued:
                    con.execute(sql)
                con.commit()
        except BaseException:
            con.rollback()
            raise

    def _write(self, sql: str, staged: Optional[str]) -> None:
        """A data statement: kept for the end of the transaction, or run at once outside one."""
        if self._session.queue is not None:
            self._session.queue.append((sql, staged))
            return
        self._execute(sql)
        if staged is not None:
            self._execute(f"DROP TABLE {staged}")

    # -- what is stored

    def _stored_columns(self, table: str) -> dict:
        """The columns of the table as Iceberg stores them. A table that is missing may be one a rebuild stopped on, between
        dropping it and renaming its copy into place: the rows are in the newest copy, which is put back."""
        if not self._namespace_exists():
            return {}
        columns = self._describe(table)
        if not columns:
            copies = self._rebuild_copies(table)
            if copies:
                self._execute(f"ALTER TABLE {self._table(max(copies))} RENAME TO {quote(table)}")
                columns = self._describe(table)
        return columns

    def _namespace_exists(self) -> bool:
        """Asked of the catalog, not of DuckDB: once DuckDB has looked for a namespace that is not there it goes on saying so, even
        after it has created it, and the next `CREATE TABLE` in it fails."""
        session = self._session
        if self.schema not in session.namespaces and session.catalog.namespace_exists(self.schema):
            session.namespaces.add(self.schema)
        return self.schema in session.namespaces

    def _describe(self, table: str) -> dict:
        try:
            with self._reaching_storage():
                rows = self._session.con.execute(f"SELECT column_name, column_type FROM (DESCRIBE {self._table(table)})").fetchall()
        except duckdb.CatalogException:
            return {}
        return dict(rows)

    def _stored_key(self, table: str) -> list:
        """The key the catalog records for the table, read once. If the identifier fields are not what they should be (a schema
        change dropped them, or one was interrupted), they are written again."""
        session = self._session
        if self._id(table) not in session.keys:
            stored = session.catalog.table_keys(self.schema, table)
            session.keys[self._id(table)] = stored.required
            if sorted(self._identifiers(table, stored.required)) != sorted(stored.identifiers):
                self._stamp(table)
        return session.keys[self._id(table)]

    def _identifiers(self, table: str, key: list) -> list:
        columns = self._stored_columns(table)
        eligible = [k for k in key if k in columns and can_be_identifier(columns[k])]
        return eligible if len(eligible) == len(key) else []  # part of a key would call rows different that the key says are one

    def _note_created(self, table: str) -> None:
        if self._session.undo is not None:
            self._session.undo.append(("table", self.schema, table, None))

    def _note_added(self, table: str, column: str) -> None:
        if self._session.undo is not None:
            self._session.undo.append(("column", self.schema, table, column))

    def _undo(self, undo: list) -> None:
        """A flush that fails leaves no row (they are committed together), but the tables it made and the columns it added were
        committed one by one: they are taken away again, as DuckDB's rollback does, so that the destination looks as it did. What it
        widened or rewrote stays, because Iceberg cannot narrow a column, and the rows it holds are whole. Best effort: a table that
        cannot be dropped is left."""
        session = self._session
        made = {(schema, table) for kind, schema, table, _ in undo if kind == "table"}
        for kind, schema, table, column in reversed(undo):
            at = type(self)(self.settings, schema, session)
            try:
                if kind == "table":
                    at._execute(f"DROP TABLE {at._table(table)}")
                elif (schema, table) not in made:
                    at._execute(f"ALTER TABLE {at._table(table)} DROP COLUMN {quote(column)}")
                    at._stamp(table)
            except Exception:
                pass
            session.keys.pop((schema, table), None)

    def _stamp(self, table: str) -> None:
        """Names the key columns as the table's identifier fields, which every schema change DuckDB makes drops."""
        key = self._stored_key(table)
        if key:  # none are named when a key column cannot be one, which also takes back a subset named before
            self._session.catalog.set_identifier_fields(self.schema, table, self._identifiers(table, key))

    def _create(self, table: str, wanted: dict, key: list) -> None:
        """Creates the table with its key columns required, then names them as its identifier fields. Both are done now because
        neither can be later: Iceberg does not let an optional column become required."""
        self._execute(f"CREATE SCHEMA IF NOT EXISTS {quote(CATALOG)}.{quote(self.schema)}")
        self._session.namespaces.add(self.schema)
        try:
            self._execute(f"CREATE TABLE {self._table(table)} ({_definition(wanted, key)}){self._table_options}")
        except duckdb.Error as e:
            said = self._creation_error(table, e)
            if said is e:
                raise
            raise said from None  # the cause is the catalog's nested JSON, which the message replaces
        self._note_created(table)
        self._session.keys[self._id(table)] = [k for k in key if k in wanted]
        self._stamp(table)

    def _creation_error(self, table: str, e: duckdb.Error) -> Union[SdkException, duckdb.Error]:
        """Why a table cannot be created, when the catalog says its folder is taken. A table that was renamed in the catalog keeps its
        folder, so the new table of the old name is refused for every sync after, and the catalog's own text is a nested JSON error. Any
        other error is left as it is."""
        taken = re.search(r"conflicts with existing table or namespace at location '([^']+)'", str(e))
        if not taken:
            return e
        folder = taken.group(1)
        try:
            holders = [t for t in self._session.catalog.tables_at(self.schema, folder) if t != table]
        except SdkException:
            holders = []
        where = f"cannot create table '{table}' in namespace '{self.schema}': its folder {folder}"
        if holders:
            return SdkException(f"{where} is used by table {', '.join(repr(t) for t in holders)}. Was it renamed in the catalog? "
                                f"Rename it back to '{table}', or drop it, and sync again.")
        return SdkException(f"{where} is already used by another table or namespace in the catalog. If a table was renamed, rename it back to "
                            f"'{table}'; otherwise remove what keeps the folder. Then sync again.")

    def _rebuild(self, table: str, changes: dict, key: list) -> None:
        """Rewrites the table into a new one that has these column types and this key, which is how a type Iceberg does not
        change in place, a changed key and a key that is new to an empty table are applied. The rows are converted, not lost."""
        existing = self._stored_columns(table)
        final = {name: changes.get(name, kind) for name, kind in existing.items()}
        remedy = f"Fix the values at the source, or drop {self.schema}.{table} in the catalog and sync again."
        with self._reaching_storage():
            check_rows_fit_key(self._session.con, self._table(table), self.schema, table, key, remedy)
        for stale in self._rebuild_copies(table):  # left by a rebuild that stopped before it dropped the table
            self._execute(f"DROP TABLE {self._table(stale)}")
        copy = f"{table}{REBUILD_SUFFIX}{time.time_ns()}"
        self._execute(f"CREATE TABLE {self._table(copy)} ({_definition(final, key)}){self._table_options}")
        select = ", ".join(_converted(existing[n], final[n], n) for n in final)
        self._execute(f"INSERT INTO {self._table(copy)} ({', '.join(quote(n) for n in final)}) "
                      f"SELECT {select} FROM {self._table(table)}")
        try:  # a conversion can make two keys one (two big integers that are one double): the table is not dropped for that
            with self._reaching_storage():
                check_rows_fit_key(self._session.con, self._table(copy), self.schema, table, key, remedy)
        except SdkException:
            self._execute(f"DROP TABLE {self._table(copy)}")
            raise
        self._execute(f"DROP TABLE {self._table(table)}")
        self._execute(f"ALTER TABLE {self._table(copy)} RENAME TO {quote(table)}")
        self._session.keys[self._id(table)] = [k for k in key if k in final]
        self._stamp(table)

    def _rebuild_copies(self, table: str) -> list:
        prefix = table + REBUILD_SUFFIX
        rows = self._session.con.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = ? AND schema_name = ?",
                                         [CATALOG, self.schema]).fetchall()
        return [name for (name,) in rows if name.startswith(prefix) and name[len(prefix):].isdigit()]

    def _is_empty(self, table: str) -> bool:
        with self._reaching_storage():
            return self._session.con.execute(f"SELECT 1 FROM {self._table(table)} LIMIT 1").fetchone() is None

    def _check_ascii(self, table: str) -> None:
        """DuckDB's iceberg extension cannot write a data file whose storage path has a character other than ASCII (it stores the path
        as bytes and refuses the conversion), and a table's path has the names of its namespace and of the table. Fivetran naming
        gives ASCII names."""
        if not (table.isascii() and self.schema.isascii()):
            raise SdkException(
                f"table {self.schema}.{table}: DuckDB's iceberg extension cannot write to a table whose name or namespace has "
                "characters other than ASCII, because they are part of its path in storage. Use Fivetran naming "
                "(`--naming FIVETRAN`), which converts such names, or rename them at the source.")

    def _check_not_a_rebuild_copy(self, table: str) -> None:
        """A table that is being rewritten is copied under a name that ends in REBUILD_SUFFIX and digits, and a copy that is found
        left over is dropped or put back in place of the table by that name alone. A source table with such a name would be taken for
        one, and lost, so it is refused."""
        if _REBUILD_COPY.search(table):
            raise SdkException(
                f"table {self.schema}.{table}: a name that ends in '{REBUILD_SUFFIX}' and digits is one this destination gives the "
                "copy of a table it rewrites, and would take this table for one. Rename the table at the source.")

    def _check_unique(self, staged: str, key: list) -> None:
        """MERGE inserts two rows that are new and have one key side by side without a word, which would leave a table with a key it
        does not keep. The runner never sends two rows for one key, but text such as '01' and '1' are two keys until they are a
        number."""
        columns = ", ".join(quote(k) for k in key)
        if self._session.con.execute(f"SELECT 1 FROM {staged} GROUP BY {columns} HAVING count(*) > 1 LIMIT 1").fetchone():
            raise SdkException(f"two rows have the same primary key {key} once their values have the types of the table")

    # -- names

    def _id(self, table: str) -> tuple:
        return self.schema, table

    def _table(self, table: str) -> str:
        return f"{quote(CATALOG)}.{quote(self.schema)}.{quote(table)}"

    @staticmethod
    def _match(key: list) -> str:
        return " AND ".join(f"t.{quote(k)} = s.{quote(k)}" for k in key)

    def _execute(self, sql: str) -> None:
        with self._reaching_storage():
            self._session.con.execute(sql)


def _converted(old: str, new: str, column: str) -> str:
    """What the rewrite selects for a column: the column as it is, or converted to its new type."""
    return converted(old, new, column) if new != old else quote(column)


def _definition(columns: dict, key: list) -> str:
    return ", ".join(f"{quote(name)} {kind}{' NOT NULL' if name in key else ''}" for name, kind in columns.items())


def _catalog_secret(catalog: CatalogSettings) -> str:
    options = ["TYPE ICEBERG"]
    if catalog.token is not None:
        options.append(f"TOKEN {literal(catalog.token)}")
    else:
        options.append(f"CLIENT_ID {literal(catalog.client_id)}")
        options.append(f"CLIENT_SECRET {literal(catalog.client_secret)}")
        if catalog.scope is not None:
            options.append(f"OAUTH2_SCOPE {literal(catalog.scope)}")
        options.append(f"OAUTH2_SERVER_URI {literal(catalog.token_url)}")  # DuckDB wants it, though the specification names a default
    return f"CREATE OR REPLACE SECRET {CATALOG_SECRET} ({', '.join(options)})"


def _storage_secret(storage: StorageSettings) -> str:
    options = ["TYPE S3", f"REGION {literal(storage.region)}"]
    if storage.provider == "static":
        options.append(f"KEY_ID {literal(storage.access_key_id)}")
        options.append(f"SECRET {literal(storage.secret_access_key)}")
        if storage.session_token is not None:
            options.append(f"SESSION_TOKEN {literal(storage.session_token)}")
    else:
        options.append("PROVIDER credential_chain")
        if storage.profile is not None:
            options.append(f"PROFILE {literal(storage.profile)}")
    if storage.endpoint is not None:
        options.append(f"ENDPOINT {literal(storage.endpoint)}")
    options.append(f"URL_STYLE {literal(storage.url_style)}")
    options.append(f"USE_SSL {'true' if storage.use_ssl else 'false'}")
    return f"CREATE OR REPLACE SECRET {STORAGE_SECRET} ({', '.join(options)})"
