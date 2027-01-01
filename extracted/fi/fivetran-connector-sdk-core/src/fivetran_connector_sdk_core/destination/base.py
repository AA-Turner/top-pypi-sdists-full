"""What the runner needs of a destination: the place that holds the tables of a sync."""
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from datetime import datetime


class Destination(ABC):
    """Where a sync is written.

    The runner decides what is written: which columns and types a table has, which rows are replaced, updated or deleted, and
    when. A destination applies that in its own way and tells the runner what it holds. Every table, column and type the runner
    names is the core's own (DuckDB's type names); a destination that stores them differently maps them, and reports what is
    stored.

    A destination is made from its settings, which touches nothing: `description` can be logged before `open` connects it, and
    `close` is safe on one that never opened.
    """

    schema: str
    """The default schema: where a table that declares none goes, and what a declared schema is put after."""

    description: str
    """Where it writes, for the log."""

    results_hint: str
    """How to look at what a sync wrote, for the log."""

    supports_files = False
    """Whether a source may upload files. They are kept on this machine, under the project, and a row names its file, which only a
    destination that is local to the project can offer."""

    @abstractmethod
    def open(self) -> None:
        """Connects. Raises `SdkException` when it cannot."""

    @abstractmethod
    def close(self) -> None:
        ...

    @abstractmethod
    def naming_strategy(self, wanted: str) -> str:
        """The naming strategy this destination was first used with, which is kept for good; `wanted` is kept if there is none."""

    @abstractmethod
    def deferred_truncates(self) -> str:
        """The text `keep_deferred_truncates` last kept: the deferred truncates a sync left when it failed after a checkpoint
        (empty if none)."""

    @abstractmethod
    def keep_deferred_truncates(self, text: str) -> None:
        """Keeps `text` in place of what was kept; empty text forgets it."""

    @abstractmethod
    def in_schema(self, schema: str) -> "Destination":
        """The same destination, for the tables of `schema`, which is created with its first table. It shares the connection:
        closing it is up to the destination it came from."""

    @abstractmethod
    def columns(self, table: str) -> dict:
        """The column names of an existing table, in order, with their types (empty if there is no such table)."""

    @abstractmethod
    def ensure_table(self, table: str, columns: dict, key: list, declared_key: bool = False) -> dict:
        """Creates the table, or adds the columns it lacks and widens an existing column to the type that holds what it had and
        what is coming. A table whose key is declared (`declared_key`) is rebuilt if the key changed or a key column had to be
        widened, and any table with a key is rebuilt if its key changed. A key change the rows cannot satisfy raises. Returns the
        table's columns."""

    @abstractmethod
    def mark_deleted_before(self, table: str, cutoff: datetime) -> None:
        """Soft-deletes the rows synced before `cutoff` (a timestamp with a time zone); the table gets its `_fivetran_deleted`
        column if it has none."""

    @abstractmethod
    def upsert(self, table: str, types: dict, key: list, rows: list) -> None:
        """Inserts the rows, replacing those with the same key."""

    @abstractmethod
    def update(self, table: str, types: dict, key: list, rows: list) -> None:
        """Sets the columns each row brings on the row with the same key; a row with no match is ignored."""

    @abstractmethod
    def transaction(self) -> AbstractContextManager:
        """What is written inside is committed together when the block ends, and dropped if it raises."""

    def file_path(self, table: str, key_columns: list, key_values: tuple):
        """The `_fivetran_file_path` of the row with this key, if the table and the row have one."""
        return None

    def rows_with_file_path(self, table: str, path: str) -> int:
        return 0


def quote(name: str) -> str:
    """The name as a quoted SQL identifier, which every destination writes the same way."""
    return '"' + name.replace('"', '""') + '"'
