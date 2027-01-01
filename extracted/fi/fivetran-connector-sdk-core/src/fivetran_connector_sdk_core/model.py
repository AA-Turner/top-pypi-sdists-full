"""What crosses the boundary between a front end (the Connector SDK) and the core: plain values, no behaviour.

A front end describes the tables it declares (`Table`, `Column`), then hands the core one `Record`, `Truncate`, `FileChunk`,
`Checkpoint`, `Warning` or `Task` per operation. A record's `row_data` is the compact encoding of a row: for each column, one
prefix byte (see `constants.CELL_*`) and the payload. The core decodes it; the front end encodes it.
"""
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Dict, List, Optional


class DataType(IntEnum):
    """The type a column is declared with. The numbers are Fivetran's `DataType`."""
    UNSPECIFIED = 0
    BOOLEAN = 1
    SHORT = 2
    INT = 3
    LONG = 4
    DECIMAL = 5
    FLOAT = 6
    DOUBLE = 7
    NAIVE_DATE = 8
    NAIVE_DATETIME = 9
    UTC_DATETIME = 10
    BINARY = 11
    XML = 12
    STRING = 13
    JSON = 14
    NAIVE_TIME = 15


@dataclass
class DecimalParams:
    precision: int = 0
    scale: int = 0


@dataclass
class Column:
    name: str
    type: DataType = DataType.UNSPECIFIED
    primary_key: bool = False
    decimal: Optional[DecimalParams] = None


@dataclass
class Table:
    """A table the source declares. `schema` is the one it names, or `None` if it names none."""
    name: str
    columns: List[Column] = field(default_factory=list)
    schema: Optional[str] = None


@dataclass(frozen=True)
class SchemaResult:
    """The tables the source declares, or `not_supported` if it declares none."""
    tables: Optional[List[Table]] = None
    not_supported: bool = False


class RecordType(IntEnum):
    UPSERT = 0
    UPDATE = 1
    DELETE = 2


@dataclass(frozen=True)
class Record:
    """A row operation. `row_data` is the compact encoding: per column, one prefix byte and the payload. `schema` is the
    schema the source declared the table in; `None` when it declared none."""
    table: str
    type: RecordType
    row_data: Dict[str, bytes]
    schema: Optional[str] = None


@dataclass(frozen=True)
class Truncate:
    """Marks the rows of a table that were synced before this call as deleted: those still waiting too, but not the rows that
    come after it. That happens at the next checkpoint or, if `deferred`, only when the source's update ends well: if the sync
    fails after a checkpoint that follows the call, the next sync (it must start from a state) applies it.
    `schema` is the schema the source declared the table in; `None` when it declared none."""
    table: str
    schema: Optional[str] = None
    deferred: bool = False


@dataclass(frozen=True)
class FileChunk:
    """A piece of an uploaded file; the last one is empty. Sent ahead of the row that describes the file."""
    storage_name: str
    file_path: str
    chunk_data: bytes
    is_last: bool
    expected_bytes: Optional[int] = None
    schema: Optional[str] = None


@dataclass(frozen=True)
class Checkpoint:
    state_json: str


@dataclass(frozen=True)
class Warning:
    """`message` is JSON: {"message": ...}."""
    message: str


@dataclass(frozen=True)
class Task:
    """An error the source reports. `message` is JSON: {"message": ..., "trace": ...}."""
    message: str
