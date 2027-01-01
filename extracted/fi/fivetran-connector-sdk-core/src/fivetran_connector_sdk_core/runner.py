"""Runs a source in this process and writes what it emits to a destination: a local DuckDB file, or an Iceberg catalog.

The tables the source declares are created at the first write (or brought up to date, if an earlier run left them), and
any other table is made from the rows it receives. Rows are kept in memory, and each checkpoint writes them to the destination,
then saves the state. If the source fails, what came after its last checkpoint is dropped. A sync that ends well
writes the rest.
"""
import functools
import hashlib
import json
import os
import tempfile
import time
from base64 import b64encode
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from fivetran_connector_sdk_core import tasks
from fivetran_connector_sdk_core.cells import decode_row_data, declared_type, merge, value_type
from fivetran_connector_sdk_core.constants import (
    CHECKPOINT_RECORDED, COUNT_LABELS, DEFERRED_TRUNCATES_DROPPED, FILE_PATH, FILE_UPLOADED, FILES_DIR, FILES_NOT_SUPPORTED, FINAL_CHECKPOINT, FIVETRAN_DELETED,
    FIVETRAN_ID, FIVETRAN_SYNCED, NAMING_IGNORED, NEVER_CHECKPOINTED, RESULTS_HINT, SCHEMA, SCHEMA_CHANGE_DETECTED, MIXED_SCHEMA_NAMES_DECLARATION,
    MIXED_SCHEMA_NAMES_OPERATIONS, SCHEMA_NAME_REQUIRED, SCHEMA_NAME_NOT_ALLOWED, SCHEMA_NOT_PROVIDED, SCHEMA_TIP, STATE_FILE, TABLE_CREATED, TABLE_TRUNCATED, WAREHOUSE_FILE, WARNING_LIMIT)
from fivetran_connector_sdk_core.destination import Destination, destination_config
from fivetran_connector_sdk_core.destination.duckdb_destination import DuckDbDestination
from fivetran_connector_sdk_core.destination.iceberg_destination import IcebergDestination
from fivetran_connector_sdk_core.errors import ConnectorTask, SdkException
from fivetran_connector_sdk_core.files import FileStore, resolve_path
from fivetran_connector_sdk_core.license_notice import notify_license
from fivetran_connector_sdk_core.log import Icon, Level, forget_warnings, log, warn_once
from fivetran_connector_sdk_core.model import Checkpoint, DataType, FileChunk, Record, RecordType, Task, Truncate, Warning
from fivetran_connector_sdk_core.protocol import Source
from fivetran_connector_sdk_core.renaming import Renaming
from fivetran_connector_sdk_core.version_check import check_newer_version


class _Pending:
    """What is to be written to one row: an upsert replaces it, an update only changes the columns it names."""

    def __init__(self, upsert: bool, row: dict):
        self.upsert = upsert
        self.row = row


class _Table:
    """A table of the sync: its declared columns, its key and the rows waiting for the next checkpoint."""

    def __init__(self, schema: str, name: str, declared: Dict[str, str], key: List[str], hashed_key: bool,
                 is_declared: bool = False):
        self.schema = schema  # the destination schema
        self.name = name
        self.is_declared = is_declared  # `schema()` declares it, as opposed to made from the rows it gets
        self.declared = declared
        self.key = key
        self.hashed_key = hashed_key
        self.pending: Dict[tuple, _Pending] = {}
        self.truncate_before: Optional[datetime] = None  # the next flush deletes the rows synced before this: the latest truncate
        self.deferred_cutoff: Optional[datetime] = None  # a deferred truncate waits for the end of the sync, with the time it was called
        self.seen: Dict[str, str] = {}  # the type of each column's values so far, over every record, replaced or not
        self.upserted = set()  # a hash of the key of every row this sync has upserted, flushed or not

    def note_types(self, row: dict):
        for column, cell in row.items():
            kind = value_type(cell)
            if kind:
                self.seen[column] = kind if column not in self.seen else merge(self.seen[column], kind)

    def pending_upserts(self) -> bool:
        return any(p.upsert for p in self.pending.values())

    def clear(self, seen: bool = True):
        """Forgets the waiting rows (and, unless `seen` is False, the types seen so far)."""
        self.pending = {}
        self.truncate_before = None
        if seen:
            self.seen = {}


def _fails_the_sync(method):
    """The first error an operation raises ends the sync, wherever it was raised. Every later operation raises it again, and so
    does the end of update(), so that a source cannot carry on to a sync that succeeds by catching the error, or because the
    thread that got it died. Fivetran fails the sync at the first one."""
    @functools.wraps(method)
    def operation(self, *args):
        if self.failure is not None:
            raise self.failure
        try:
            return method(self, *args)
        except Exception as e:
            self.failure = e
            raise
    return operation


class _Sync:
    """What the source's operations are delivered to (`protocol.Sink`)."""

    def __init__(self, destination: Destination, renaming: Renaming, files: FileStore, state_path: str, counts: dict):
        self.destination = destination
        self.renaming = renaming
        self.files = files
        self.state_path = state_path
        self.tables: Dict[tuple, _Table] = {}  # by (the schema the connector declared or None, the table's own name)
        self.databases: Dict[str, Destination] = {destination.schema: destination}  # the destination, as seen from each schema
        self.declared_created = False
        self.tables_declared = False  # whether schema() declared tables: if not, the first operation decides whether operations name a schema
        self.expects_schema_name: Optional[bool] = None  # whether every operation is expected to pass a schema name; None until schema() or the first operation decides
        self.renamed: Dict[tuple, str] = {}  # what each renamed schema, table and column was called first, to notice two that become one
        self.last_state = None
        self.warnings = 0
        self.file_paths: Dict[tuple, str] = {}  # the file each row is to have once the waiting rows are written
        self.stale_files: List[tuple] = []  # files that no row will point to, deleted if no other row does either
        self.counts = counts
        self.failure: Optional[BaseException] = None  # the first error an operation raised
        self.clock: Optional[datetime] = None  # the last time given out by `_now`
        self.kept = ""  # the deferred truncates the destination keeps for a sync that fails after a checkpoint

    def declare(self, tables):
        """The tables the schema declares. They are created by the first flush, so a sync that fails before its first
        checkpoint leaves nothing behind. Tables are all declared with a schema name or all without one."""
        has_schema_name = [table.schema is not None for table in tables]  # one flag per declared table
        if any(has_schema_name) and not all(has_schema_name):
            raise SdkException(MIXED_SCHEMA_NAMES_DECLARATION)
        self.tables_declared = bool(tables)  # a schema() that declares no tables declares nothing: the first operation decides
        self.expects_schema_name = any(has_schema_name) if tables else None  # all tables name a schema, or none does
        self.counts["Schema changes"] = len(tables)
        for table in tables:
            schema = self.renaming.schema(table.schema, self.destination.schema)
            declared = {}
            for column in table.columns:
                kind = declared_type(column)
                if column.type is DataType.DECIMAL and kind != f"DECIMAL({column.decimal.precision},{column.decimal.scale})":
                    log(f"column {column.name} of table {table.name} is declared DECIMAL({column.decimal.precision},{column.decimal.scale}), "
                        f"which is not a decimal (the precision is 1 to 38, and the scale at most the precision): it is made {kind}, "
                        "and a value that does not fit becomes NULL", Level.WARNING)
                # A key that is only listed in `primary_key` has no type: as in Core, its values give it one, like any other
                # column `schema()` does not type. Of two columns that rename to one name, the first is the one that is kept.
                if kind:
                    self._renamed("column", (schema, self.renaming.table(table.name)), self.renaming.table(table.name), self.renaming.column(column.name), column.name)
                    declared.setdefault(self.renaming.column(column.name), kind)
            key = [self.renaming.column(c.name) for c in table.columns if c.primary_key]
            declared_table = _Table(schema, self.renaming.table(table.name), declared, key or [FIVETRAN_ID], not key, True)
            self.tables[(table.schema, table.name)] = declared_table
            log(SCHEMA_CHANGE_DETECTED.format(schema=schema, table=declared_table.name))

    def _now(self) -> datetime:
        """The time of an operation. Each is later than the one before, so that a truncate (which deletes the rows synced before it)
        never meets a row of the same moment."""
        now = datetime.now(timezone.utc)
        if self.clock is not None and now <= self.clock:
            now = self.clock + timedelta(microseconds=1)
        self.clock = now
        return now

    def _table(self, source_schema: Optional[str], source_name: str) -> _Table:
        if (source_schema, source_name) not in self.tables:
            schema, name = self.renaming.schema(source_schema, self.destination.schema), self.renaming.table(source_name)
            self._renamed("table", (schema,), schema, name, source_name)
            self.tables[(source_schema, source_name)] = _Table(schema, name, {}, [FIVETRAN_ID], True)
        return self.tables[(source_schema, source_name)]

    def _check_schema_use(self, schema: Optional[str], table: str) -> None:
        """Every operation must either pass a schema name or none must. If schema() declared no tables, the first operation decides this."""
        has_schema_name = schema is not None
        if self.expects_schema_name is None:
            self.expects_schema_name = has_schema_name
            return
        if has_schema_name != self.expects_schema_name:
            if not self.tables_declared:
                message = MIXED_SCHEMA_NAMES_OPERATIONS
            elif has_schema_name:
                message = SCHEMA_NAME_NOT_ALLOWED
            else:
                message = SCHEMA_NAME_REQUIRED
            raise SdkException(message.format(table=table))

    def _renamed(self, kind: str, scope: tuple, where: str, renamed: str, source: str) -> None:
        """Says so, once, when two names of the source become one: their tables are one table, and of two columns a row keeps
        only the first value."""
        known = self.renamed.setdefault((kind, scope, renamed), source)
        if known != source and (kind, scope, renamed, source) not in self.renamed:
            self.renamed[(kind, scope, renamed, source)] = source
            effect = "their rows are written to one table" if kind == "table" else "a row keeps only the value of the first"
            log(f"{kind}s '{known}' and '{source}' both become '{renamed}' in {where}: {effect}", Level.WARNING)

    def resume_deferred_truncates(self, started_fresh: bool):
        """Takes up the deferred truncates an earlier sync left when it failed after a checkpoint (see `_keep_deferred_truncates`):
        they wait for the end of this sync like those it makes, and a call for the same table replaces them. A sync that starts
        fresh (no state, and no state file: a reset, or another machine) is a new one: what was kept belonged to the state it lost.
        A state file that holds `{}` is a state, one that a checkpoint saved."""
        self.kept = self.destination.deferred_truncates()
        if not self.kept:
            return
        if started_fresh:
            log(DEFERRED_TRUNCATES_DROPPED, Level.WARNING)
            self.forget_deferred_truncates()
            return
        try:
            for schema, table, cutoff in json.loads(self.kept):
                self._table(schema, table).deferred_cutoff = datetime.fromisoformat(cutoff)
        except (TypeError, ValueError) as e:
            raise SdkException(f"cannot read the deferred truncates an earlier sync left: {e}") from e

    def _keep_deferred_truncates(self):
        """What a failed sync must not lose: the deferred truncates called before this checkpoint, which the state it saves does
        not tell the source to call again. The next sync applies them when it ends well."""
        pending = sorted(([schema, name, table.deferred_cutoff.isoformat()] for (schema, name), table in self.tables.items()
                          if table.deferred_cutoff is not None), key=lambda p: (p[0] or "", p[1]))
        text = json.dumps(pending) if pending else ""
        if text != self.kept:
            self.destination.keep_deferred_truncates(text)
            self.kept = text

    def forget_deferred_truncates(self):
        if self.kept:
            self.destination.keep_deferred_truncates("")
            self.kept = ""

    def _db(self, table: _Table) -> Destination:
        """The destination, for the schema of `table`."""
        if table.schema not in self.databases:
            self.databases[table.schema] = self.destination.in_schema(table.schema)
        return self.databases[table.schema]

    # -- protocol.Sink
    @_fails_the_sync
    def record(self, record: Record):
        self._check_schema_use(record.schema, record.table)
        table = self._table(record.schema, record.table)
        row = {}
        stripped = []
        for name, cell in decode_row_data(record.row_data, stripped).items():
            self._renamed("column", (table.schema, table.name), table.name, self.renaming.column(name), name)
            row.setdefault(self.renaming.column(name), cell)
        for name in stripped:
            warn_once((table.schema, table.name, self.renaming.column(name), "null characters"),
                      f"column {self.renaming.column(name)} of table {table.schema}.{table.name} has a value with null characters (\\x00): they are removed")
        if table.hashed_key:
            row[FIVETRAN_ID] = _hash(row)
        for column in table.key:
            if row.get(column) is None:
                raise SdkException(
                    f"Null primary key found while syncing table {table.schema}.{table.name}. Primary Key {column} is null in object.")
        table.note_types(row)
        row[FIVETRAN_DELETED] = record.type is RecordType.DELETE
        row[FIVETRAN_SYNCED] = self._now().isoformat()
        key = tuple(row[c] for c in table.key)
        earlier = table.pending.get(key)
        if record.type is not RecordType.DELETE:
            self._track_file(record.schema, record.table, table, row, key)
        if record.type is RecordType.UPSERT:
            table.pending[key] = _Pending(True, row)
            table.upserted.add(hash(key))
            self.counts["Upserts"] += 1
        else:
            if earlier is None:
                table.pending[key] = _Pending(False, row)
            else:
                earlier.row.update(row)
            self.counts["Updates" if record.type is RecordType.UPDATE else "Deletes"] += 1

    @_fails_the_sync
    def truncate(self, truncate: Truncate):
        # The rows synced before this call are deleted, those waiting among them: the next flush writes them, then deletes. A
        # deferred truncate waits for the sync to end well, if need be a later one (see `_keep_deferred_truncates`). A later deferred
        # call for the table replaces an earlier deferred one; it does not cancel a normal truncate.
        self._check_schema_use(truncate.schema, truncate.table)
        table = self._table(truncate.schema, truncate.table)
        if truncate.deferred:
            table.deferred_cutoff = self._now()
            return
        table.truncate_before = self._now()
        self.counts["Truncates"] += 1
        log(TABLE_TRUNCATED.format(schema=table.schema, table=table.name))

    def _track_file(self, source_schema: Optional[str], source_name: str, table: _Table, row: dict, key: tuple):
        """A row that is given another file (or none) leaves its old file stale."""
        if FILE_PATH not in row:
            return
        incoming = row[FILE_PATH] or None
        row_key = (source_schema, source_name, key)
        existing = self.file_paths.get(row_key) or self._db(table).file_path(table.name, table.key, key)
        if incoming is not None:
            self.file_paths[row_key] = incoming
        else:
            self.file_paths.pop(row_key, None)
        if existing is not None and existing != incoming:
            self.stale_files.append((table, source_name, existing))

    def _delete_stale_files(self):
        """After a write: deletes the files no row points to any more, and the folders that are left empty."""
        root = os.path.dirname(self.files.directory)
        for table, source_name, path in self.stale_files:
            if self._db(table).rows_with_file_path(table.name, path):
                continue
            try:
                location = resolve_path(self.files.directory, table.schema, source_name, path)
                os.unlink(location)
                folder = os.path.dirname(location)
                while folder != root and not os.listdir(folder):
                    os.rmdir(folder)
                    folder = os.path.dirname(folder)
            except (OSError, ValueError):
                pass  # a file that is already gone, or cannot be removed, is not worth failing the sync for
        self.stale_files = []
        self.file_paths = {}

    @_fails_the_sync
    def file_chunk(self, chunk: FileChunk):
        if not self.destination.supports_files:
            raise SdkException(FILES_NOT_SUPPORTED)
        self._check_schema_use(chunk.schema, chunk.storage_name)
        stored = self.files.chunk(self.renaming.schema(chunk.schema, self.destination.schema), chunk.storage_name, chunk.file_path,
                                  chunk.chunk_data, chunk.is_last, chunk.expected_bytes)
        if stored:
            log(FILE_UPLOADED.format(path=chunk.file_path, target=stored))

    @_fails_the_sync
    def checkpoint(self, checkpoint: Checkpoint):
        self.flush()
        self._keep_deferred_truncates()  # before the state: if this fails, the state still says to call it again
        self.last_state = checkpoint.state_json
        _write_atomically(self.state_path, _state_text(json.loads(checkpoint.state_json)))
        self.counts["Checkpoints"] += 1
        log(CHECKPOINT_RECORDED.format(state=checkpoint.state_json))

    def warning(self, warning: Warning):
        if self.warnings < WARNING_LIMIT:
            self.warnings += 1
            message, trace = tasks.parse(warning.message, "warning message")
            log(message + (f"\n{trace}" if trace else ""), Level.WARNING)

    @_fails_the_sync
    def task(self, task: Task):
        raise ConnectorTask(*tasks.parse(task.message, "task message"))

    def apply_deferred_truncates(self):
        """Called when the source's update ended well: the next flush deletes, in the same transaction as the rows still waiting,
        what each deferred truncate found synced before it was called."""
        for table in self.tables.values():
            if table.deferred_cutoff is not None:
                # a normal truncate still waiting for a flush may be later than the deferred one
                table.truncate_before = max(filter(None, (table.truncate_before, table.deferred_cutoff)))
                table.deferred_cutoff = None
                self.counts["Truncates"] += 1
                log(TABLE_TRUNCATED.format(schema=table.schema, table=table.name))

    # -- writing
    def flush(self):
        """Writes everything waiting, all or nothing. Tables with upserts go first; if one of them is a declared table, the
        other declared tables are created before the updates, deletes and truncates are applied (an update or truncate does
        not create a table, so it has to find them). The first flush also creates the declared tables that are still missing,
        after those, so that an update or truncate that finds a declared table with no rows does not give it columns."""
        waiting = [t for t in self.tables.values() if t.pending or t.truncate_before]
        if not waiting and self.declared_created:
            return
        with self.destination.transaction():
            wrote = {}
            for table in waiting:
                if table.pending_upserts():
                    wrote[id(table)] = self._write(table)
            if any(t.is_declared and t.pending_upserts() for t in waiting):
                self._create_missing_declared()
            for table in waiting:
                if not table.pending_upserts():
                    wrote[id(table)] = self._write(table)
            if not self.declared_created:
                self._create_missing_declared()
        self.declared_created = True
        for table in waiting:
            table.clear(seen=wrote[id(table)])  # a table that was not written keeps what it has seen, as Core's buffer does
        self._delete_stale_files()

    def _create_missing_declared(self):
        for table in self.tables.values():
            if table.is_declared:
                self._create_from_declaration(table)

    def drop_waiting(self):
        self.stale_files = []
        self.file_paths = {}
        for table in self.tables.values():
            table.clear()

    def _create_from_declaration(self, table: _Table):
        """A declared table: created from its declaration, or, if an earlier run left it, brought up to it. One whose key has
        no declared type is created by its first row instead, which gives the key its type."""
        if not table.hashed_key and any(column not in table.declared for column in table.key) \
                and not self._db(table).columns(table.name):
            return
        types = {**table.declared, FIVETRAN_SYNCED: "TIMESTAMP WITH TIME ZONE"}
        self._ensure_table(table, types, [] if table.hashed_key else table.key, not table.hashed_key)

    def _ensure_table(self, table: _Table, types: dict, key: list, declared_key: bool) -> dict:
        """Creates or brings up to date the table; says so when it is created."""
        db = self._db(table)
        existed = bool(db.columns(table.name))
        actual = db.ensure_table(table.name, types, key, declared_key)
        if actual and not existed:
            log(TABLE_CREATED.format(schema=table.schema, table=table.name))
        return actual

    def _write(self, table: _Table) -> bool:
        """Writes the waiting rows; returns whether it did. Only an upsert gives a table its columns, `_fivetran_deleted`
        and `_fivetran_id`: updates, deletes and truncates change a table that has them and otherwise do nothing."""
        db = self._db(table)
        existing = db.columns(table.name)
        if table.pending_upserts():
            types = dict(table.declared)
            if table.hashed_key:
                types[FIVETRAN_ID] = "VARCHAR"
            for column, kind in table.seen.items():  # a column with only nulls or empty strings has no type: not created
                types.setdefault(column, kind)
            types[FIVETRAN_DELETED] = "BOOLEAN"
            types[FIVETRAN_SYNCED] = "TIMESTAMP WITH TIME ZONE"
            actual = self._ensure_table(table, types, table.key, table.is_declared and not table.hashed_key)
        elif existing:
            if table.is_declared:
                # A column this run declares for the first time must exist before the update writes it: DuckDB cannot
                # alter a table that the same transaction has already written to.
                self._create_from_declaration(table)
                existing = db.columns(table.name)
            # A table an upsert has already filled (it has `_fivetran_deleted`) takes the columns these updates and deletes
            # bring; any other table only widens columns it has, to hold their values.
            grows = FIVETRAN_DELETED in existing
            wanted = {c: kind for c, kind in table.seen.items()
                      if (grows or c in existing) and c not in table.declared and c not in table.key}
            actual = db.ensure_table(table.name, wanted, table.key) if wanted else existing
        else:
            return False
        db.upsert(table.name, actual, table.key, [p.row for p in table.pending.values() if p.upsert])
        db.update(table.name, actual, table.key,
                              [self._update_row(table, p.row) for p in table.pending.values() if not p.upsert])
        if table.truncate_before:
            db.mark_deleted_before(table.name, table.truncate_before)  # after the rows: those waiting were synced before it too
        return True

    @staticmethod
    def _update_row(table: _Table, row: dict) -> dict:
        """An update to a row this sync has not upserted writes an empty string as NULL, as Core does (it gives the value no
        text type); the key stays as it is, so that it still finds its row."""
        if hash(tuple(row[c] for c in table.key)) in table.upserted:
            return row
        return {column: None if cell == "" and column not in table.key else cell for column, cell in row.items()}


def _hash(row: dict) -> str:
    """The `_fivetran_id` of a table with no key: a hash of the row's columns, in name order."""
    text = "\x1f".join(f"{name}={row[name]!r}" for name in sorted(row))
    return b64encode(hashlib.sha1(text.encode("utf-8")).digest()).decode("ascii")


def _state_text(state: dict) -> str:
    """The state as it is kept in state.json: JSON without spaces."""
    return json.dumps(state, separators=(",", ":"))


def _write_atomically(path: str, text: str):
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def report(counts: dict) -> str:
    """The table of operation counts printed at the end of a sync."""
    lines = [f"{'Operation':<15} | {'Counts':<10}", "-" * 16 + "+" + "-" * 12]
    lines += [f"{label:<15} | {counts[label]:<10}" for label in COUNT_LABELS]
    return "\n".join(lines) + "\n"


def _elapsed(seconds: float) -> str:
    """HH:MM:SS.mmm: a local sync often takes well under a second."""
    milliseconds = int(seconds * 1000)
    return f"{milliseconds // 3600000:02d}:{milliseconds % 3600000 // 60000:02d}:{milliseconds % 60000 // 1000:02d}.{milliseconds % 1000:03d}"


def run(source: Source, project_path: str, configuration: Optional[dict], state: Optional[dict], apply_renaming: bool = True,
        destination: Optional[dict] = None, state_path: Optional[str] = None, fixture_dir: Optional[str] = None):
    """Runs `source`'s schema and update against `<project_path>/files/warehouse.db`, or, when `destination` (the content of
    destination.json) is given, against the Iceberg catalog it describes; the state is kept in `state_path` when it is given (the file
    the state was read from), and in `state.json` otherwise, either way. The warehouse and the state live in `<project_path>/files/`, or
    in `fixture_dir` when given (record and replay use it to leave `files/` untouched). Logs how the sync went, and raises what the source
    raised if it failed."""
    from fivetran_connector_sdk_core import __version__  # set after this module is imported
    forget_warnings()  # what a run says once, it says once in every run, whatever logger it was started with
    notify_license()
    check_newer_version(__version__)
    started = time.monotonic()
    counts = dict.fromkeys(COUNT_LABELS, 0)
    files_dir = fixture_dir or os.path.join(project_path, FILES_DIR)
    try:
        target = _destination(files_dir, destination)
    except SdkException as e:  # a destination.json that is not valid is not a sync that failed: it says what is wrong and stops
        log(str(e), Level.SEVERE, Icon.FAILURE)
        raise
    try:
        _run(source, target, files_dir, configuration, state, apply_renaming, counts, state_path)
    except BaseException as e:
        if isinstance(e, Exception):
            # The one place a failure is reported: the counts, and the error with whatever its message carries (a traceback)
            log(
                f"SYNC FAILED — elapsed {_elapsed(time.monotonic() - started)}\n{report(counts)}\n\nError: {e}\n\n"
                "See logs above for details.", Level.SEVERE)
        raise
    log(f"SYNC SUCCEEDED — total elapsed {_elapsed(time.monotonic() - started)}\n{report(counts)}")
    if not counts["Checkpoints"]:
        log(NEVER_CHECKPOINTED, Level.WARNING, Icon.LIGHTNING)
    log(_results_hint(target, fixture_dir))
    return counts


def _results_hint(target: Destination, fixture_dir: Optional[str]) -> str:
    """The hint for viewing the results; record and replay pass a `fixture_dir` that is not `files/`, so it names that file."""
    if fixture_dir is not None and isinstance(target, DuckDbDestination):
        try:
            display_path = os.path.relpath(target.path)
        except ValueError:  # on Windows, a path on another drive has no relative form
            display_path = os.path.abspath(target.path)
        return RESULTS_HINT.replace(f"{FILES_DIR}/{WAREHOUSE_FILE}", display_path)
    return target.results_hint


def _destination(files_dir: str, settings: Optional[dict]) -> Destination:
    """The local file, or the Iceberg catalog `settings` describes (raises `SdkException` if they are not valid)."""
    if settings is None:
        return DuckDbDestination(os.path.join(files_dir, WAREHOUSE_FILE), SCHEMA)
    return IcebergDestination(destination_config.parse(settings))


def _negotiate_naming(destination: Destination, apply_renaming: bool) -> bool:
    requested_naming = "FIVETRAN_NAMING" if apply_renaming else "SOURCE_NAMING"
    if destination.naming_strategy(requested_naming) != requested_naming:  # the first run decides it for good
        log(NAMING_IGNORED, Level.WARNING)
        return not apply_renaming
    return apply_renaming


def _declare_schema(source: Source, configuration: Optional[dict], sync: "_Sync") -> None:
    response = source.schema(configuration)
    if response.not_supported:
        log(SCHEMA_NOT_PROVIDED, icon=Icon.INFO)
        log(SCHEMA_TIP)
    else:
        sync.declare(response.tables or [])


def _update(source: Source, configuration: Optional[dict], state: Optional[dict], sync: "_Sync", files: FileStore) -> None:
    try:
        source.update(configuration, state, sync)
        if sync.failure is not None:  # an operation failed in a thread, or the source caught the error
            raise sync.failure
    except BaseException:
        files.abort()
        sync.drop_waiting()
        raise


def _run(source: Source, destination: Destination, files_dir: str, configuration: Optional[dict], state: Optional[dict],
         apply_renaming: bool, counts: dict, state_path: Optional[str] = None):
    os.makedirs(files_dir, exist_ok=True)
    if state_path:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
    log(destination.description, icon=Icon.INFO)
    log(f"previous state:\n{json.dumps(state or {})}")
    destination.open()
    files = None
    try:
        apply_renaming = _negotiate_naming(destination, apply_renaming)
        files = FileStore(files_dir)
        sync = _Sync(destination, Renaming(apply_renaming), files, state_path or os.path.join(files_dir, STATE_FILE), counts)
        _declare_schema(source, configuration, sync)
        sync.resume_deferred_truncates(not state and not os.path.exists(sync.state_path))
        _update(source, configuration, state, sync, files)
        sync.apply_deferred_truncates()
        log(FINAL_CHECKPOINT)
        sync.flush()
        sync.forget_deferred_truncates()
        if sync.last_state is None and not (state_path and os.path.exists(state_path)):
            # a sync that never checkpointed keeps the state it started with; a file the user gave already holds it
            _write_atomically(sync.state_path, _state_text(state or {}))
    finally:
        if files:
            counts["File uploads"] = files.completed
        destination.close()
