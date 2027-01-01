from __future__ import annotations

import errno
import gzip
import hashlib
import json
import logging
import math
import shutil
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import ibis
import ibis.expr.datatypes as dt

from segmentstream._ingestion._errors import IngestionDataError
from segmentstream._ingestion._resource import IngestionResource

DEFAULT_FILE_MAX_BYTES = 64 * 1024 * 1024
#: A compressed spool file holds on disk at most this share of the disk's free space, measured
#: when it is opened: the invocations that share an instance's local disk each take a part of
#: what is left.
FREE_DISK_SHARE = 4
#: The smallest compressed spool file worth writing; with less room a call fails, saying how
#: much of the disk was free.
MIN_FILE_BYTES = 1024 * 1024
#: The most a gzip writer holds back before it writes it to its file (its buffer and its
#: compressor's), and what closing it then adds (its last block and trailer).
_COMPRESSOR_HOLDS = 128 * 1024
_COMPRESSOR_TAIL = 64
_COMPRESSION_LEVEL = 6
#: What gzip adds around its compressed data: a header (no name, no time) and a trailer.
_GZIP_FRAMING = 18


def _gzip_bound(size: int) -> int:
    """The most gzip writes for ``size`` bytes, however little they compress: zlib's
    ``deflateBound`` and the gzip framing."""
    return size + (size >> 12) + (size >> 14) + (size >> 25) + 13 + _GZIP_FRAMING


_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1


@dataclass(frozen=True, slots=True)
class SpoolFile:
    path: Path
    #: The bytes the file holds on disk, which its load uploads.
    size: int


class SpoolDiskFull(OSError):
    """The local disk has too little room free for a spool file; the call fails, and its
    attempt is retried, perhaps on an instance with more room."""


@dataclass(frozen=True, slots=True)
class SpoolPackage:
    files: tuple[SpoolFile, ...]
    row_count: int
    byte_count: int
    schema_fingerprint: str


def spool_resource(
    resource: IngestionResource,
    *,
    directory: Path,
    file_max_bytes: int = DEFAULT_FILE_MAX_BYTES,
) -> SpoolPackage:
    """Encodes every row of ``resource`` into files under ``directory``, all kept until loaded."""
    files: list[SpoolFile] = []
    spool = Spool(directory, file_max_bytes=file_max_bytes, full=files.append)
    try:
        spool.write(resource)
    except BaseException:
        # The open file's cleanup must not hide why the write failed (a full disk fails both).
        spool.discard()
        raise
    spool.flush()
    return SpoolPackage(
        files=tuple(files),
        row_count=spool.row_count,
        byte_count=spool.byte_count,
        schema_fingerprint=schema_fingerprint(resource.schema),
    )


class Spool:
    """Rows encoded to NDJSON files of at most ``file_max_bytes`` each, written one at a time.

    A file is handed to ``full`` as soon as the next row does not fit in it, and the open one
    when :meth:`flush` is called, so a caller that loads and deletes each file it is handed holds
    one file on disk however many rows pass through. Rows are read lazily from each resource
    written, and the resource is closed once read or failed.

    ``compressed`` files are gzip-compressed (BigQuery loads them as they are), and what one
    holds on disk is bounded by the disk as well: by ``1 / FREE_DISK_SHARE`` of the space free
    when the file is opened, and never more than ``file_max_bytes``, from its first row on. With
    less room than :data:`MIN_FILE_BYTES` for it, or a row that would not fit a fresh file under
    that bound alone, writing fails with :class:`SpoolDiskFull`. The rows and bytes counted are
    the rows' own, uncompressed, either way.
    """

    def __init__(
        self,
        directory: Path,
        *,
        file_max_bytes: int = DEFAULT_FILE_MAX_BYTES,
        full: Callable[[SpoolFile], None],
        compressed: bool = False,
    ) -> None:
        if file_max_bytes < 1:
            raise ValueError("The ingestion spool file size must be positive.")
        directory.mkdir(parents=True, exist_ok=False)
        self._directory = directory
        self._file_max_bytes = file_max_bytes
        self._full = full
        self._compressed = compressed
        #: What rows are written to (a gzip writer over the file, or the file) and the file.
        self._current: Any = None
        self._file: Any = None
        self._current_path: Path | None = None
        #: The open file's rows' bytes, uncompressed, and what it may hold on disk.
        self._current_size = 0
        self._bound = file_max_bytes
        #: The disk's free space when the open compressed file was opened.
        self._free = 0
        self._opened = 0
        #: Rows and encoded bytes written, over every resource.
        self.row_count = 0
        self.byte_count = 0

    def write(self, resource: IngestionResource) -> None:
        """Encodes the resource's rows, numbered from 1 within it in its errors."""
        try:
            for row_number, row in enumerate(resource, start=1):
                line = _encode_row(row, schema=resource.schema, row_number=row_number)
                if len(line) > self._file_max_bytes:
                    raise IngestionDataError(
                        f"Ingestion resource {resource.name!r} row {row_number} exceeds the "
                        "configured spool file size."
                    )
                if self._current is not None and self._would_pass_bound(len(line)):
                    self.flush()
                if self._current is None:
                    if self._compressed:
                        self._bound = self._disk_bound()
                        self._require_room(line, resource.name, row_number)
                    self._open()
                self._current.write(line)
                self._current_size += len(line)
                self.row_count += 1
                self.byte_count += len(line)
        finally:
            resource.close()

    def flush(self) -> None:
        """Closes the open file, if any, and hands it to ``full``."""
        if self._current is None or self._current_path is None:
            return
        self._current.close()
        if self._file is not self._current:
            self._file.close()
        path = self._current_path
        size = path.stat().st_size if self._compressed else self._current_size
        self._reset()
        self._full(SpoolFile(path=path, size=size))

    def discard(self) -> None:
        """Closes the open file without handing it over and deletes it; its rows are dropped
        with it. It never raises: a full disk fails the close too, and must not hide why the
        caller discards."""
        writers = [self._current, self._file]
        path = self._current_path
        self._reset()
        for writer in dict.fromkeys(writer for writer in writers if writer is not None):
            try:
                writer.close()
            except OSError:
                logging.getLogger(__name__).warning(
                    "Could not close discarded ingestion spool file %s", path, exc_info=True
                )
        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logging.getLogger(__name__).warning(
                    "Could not delete discarded ingestion spool file %s", path, exc_info=True
                )

    def _would_pass_bound(self, size: int) -> bool:
        """Whether a row of ``size`` encoded bytes would take the open file past its bound."""
        if not self._compressed:
            return self._current_size + size > self._file_max_bytes
        # Past what the file holds now, the writer may hold back up to what it was given, and a
        # row adds at most its own size: the file, once closed, stays within its bound.
        held = min(self._current_size, _COMPRESSOR_HOLDS) + _COMPRESSOR_TAIL
        return int(self._file.tell()) + held + size > self._bound

    def _require_room(self, line: bytes, resource: str, row_number: int) -> None:
        """Refuses a row that cannot fit a fresh compressed file under its bound, alone.

        A row whose text, with the most gzip could add to it, fits is spooled at once, the
        common case; only a larger one is compressed apart first, to learn its size."""
        if _gzip_bound(len(line)) <= self._bound:
            return
        # What the fresh file holds once this row alone is written and the file closed.
        compressed = len(gzip.compress(line, compresslevel=_COMPRESSION_LEVEL, mtime=0))
        if compressed <= self._bound:
            return
        raise SpoolDiskFull(
            errno.ENOSPC,
            f"The function's local disk is too full for row {row_number} of ingestion resource "
            f"{resource!r}: {self._free:,} bytes are free under {self._directory}, so a spool "
            f"file may hold {self._bound:,} bytes of it, and row {row_number} takes "
            f"{compressed:,} bytes compressed.",
        )

    def _open(self) -> None:
        suffix = ".ndjson.gz" if self._compressed else ".ndjson"
        path = self._directory / f"part-{self._opened:05d}{suffix}"
        self._current_path = path
        self._file = self._current = path.open("xb")
        self._opened += 1
        if self._compressed:
            self._current = gzip.GzipFile(
                filename="",
                mode="wb",
                fileobj=self._file,
                compresslevel=_COMPRESSION_LEVEL,
                mtime=0,
            )

    def _disk_bound(self) -> int:
        """What the file about to open may hold on disk: a share of what is free now."""
        free = self._free = shutil.disk_usage(self._directory).free
        share = free // FREE_DISK_SHARE
        if share < MIN_FILE_BYTES:
            raise SpoolDiskFull(
                errno.ENOSPC,
                f"The function's local disk is full: {free:,} bytes are free under "
                f"{self._directory}, and an ingestion spool file needs at least "
                f"{MIN_FILE_BYTES * FREE_DISK_SHARE:,} free, since it takes at most "
                f"1/{FREE_DISK_SHARE} of what is free.",
            )
        return min(self._file_max_bytes, share)

    def _reset(self) -> None:
        self._current = None
        self._file = None
        self._current_path = None
        self._current_size = 0


def schema_fingerprint(schema: ibis.Schema) -> str:
    serialized = json.dumps(
        [
            {
                "name": name,
                "type": str(data_type),
                "nullable": data_type.nullable,
            }
            for name, data_type in schema.items()
        ],
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(serialized.encode()).hexdigest()


def _encode_row(
    row: object,
    *,
    schema: ibis.Schema,
    row_number: int,
) -> bytes:
    if not isinstance(row, Mapping):
        raise IngestionDataError(f"Ingestion row {row_number} must be a mapping.")
    extra = sorted(str(column) for column in row.keys() if column not in schema)
    if extra:
        raise IngestionDataError(
            f"Ingestion row {row_number} contains undeclared columns: {', '.join(extra)}."
        )

    encoded: dict[str, object] = {}
    for column, data_type in schema.items():
        if column not in row:
            if not data_type.nullable:
                raise IngestionDataError(
                    f"Ingestion row {row_number} is missing required column {column!r}."
                )
            encoded[column] = [] if data_type.is_array() else None
            continue
        encoded[column] = _encode_value(
            row[column],
            data_type=data_type,
            column=column,
            row_number=row_number,
        )
    try:
        return (
            json.dumps(
                encoded,
                allow_nan=False,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode()
            + b"\n"
        )
    except (TypeError, ValueError, UnicodeError, RecursionError) as error:
        raise IngestionDataError(
            f"Ingestion row {row_number} contains an invalid JSON value."
        ) from error


def _encode_value(
    value: object,
    *,
    data_type: dt.DataType,
    column: str,
    row_number: int,
) -> object:
    if value is None:
        if data_type.nullable:
            return [] if data_type.is_array() else None
        raise _invalid_value(column, row_number, data_type)
    encoder = _encoder(data_type)
    return encoder(value, column, row_number, data_type)


def _encoder(data_type: dt.DataType) -> Any:
    if data_type.is_array():
        return _encode_array
    if data_type.is_boolean():
        return _encode_boolean
    if data_type.is_integer():
        return _encode_integer
    if data_type.is_floating():
        return _encode_float
    if data_type.is_decimal():
        return _encode_decimal
    if data_type.is_string():
        return _encode_string
    if data_type.is_date():
        return _encode_date
    if data_type.is_timestamp():
        return _encode_timestamp
    if data_type.is_json():
        return _encode_json
    raise AssertionError(f"Unsupported normalized ingestion type {data_type}.")


def _encode_array(
    value: object, column: str, row_number: int, data_type: dt.DataType
) -> list[object]:
    if not isinstance(data_type, dt.Array) or not isinstance(value, (list, tuple)):
        raise _invalid_value(column, row_number, data_type)
    return [
        _encode_value(
            item,
            data_type=data_type.value_type.copy(nullable=False),
            column=f"{column}[{index}]",
            row_number=row_number,
        )
        for index, item in enumerate(value)
    ]


def _encode_boolean(value: object, column: str, row_number: int, data_type: dt.DataType) -> bool:
    if isinstance(value, bool):
        return value
    raise _invalid_value(column, row_number, data_type)


def _encode_integer(value: object, column: str, row_number: int, data_type: dt.DataType) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and _INT64_MIN <= value <= _INT64_MAX:
        return value
    raise _invalid_value(column, row_number, data_type)


def _encode_float(value: object, column: str, row_number: int, data_type: dt.DataType) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        if math.isfinite(number):
            return number
    raise _invalid_value(column, row_number, data_type)


def _encode_decimal(value: object, column: str, row_number: int, data_type: dt.DataType) -> str:
    if isinstance(value, Decimal) and isinstance(data_type, dt.Decimal):
        if _valid_decimal(value, data_type):
            return format(value, "f")
    raise _invalid_value(column, row_number, data_type)


def _encode_string(value: object, column: str, row_number: int, data_type: dt.DataType) -> str:
    if isinstance(value, str):
        return value
    raise _invalid_value(column, row_number, data_type)


def _encode_date(value: object, column: str, row_number: int, data_type: dt.DataType) -> str:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()
    raise _invalid_value(column, row_number, data_type)


def _encode_timestamp(value: object, column: str, row_number: int, data_type: dt.DataType) -> str:
    if isinstance(value, datetime) and value.utcoffset() is not None:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
    raise _invalid_value(column, row_number, data_type)


def _encode_json(value: object, column: str, row_number: int, data_type: dt.DataType) -> object:
    try:
        json.dumps(value, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError):
        pass
    else:
        return value
    raise _invalid_value(column, row_number, data_type)


def _valid_decimal(value: Decimal, data_type: dt.Decimal) -> bool:
    precision = data_type.precision
    scale = data_type.scale
    if not value.is_finite() or not isinstance(precision, int) or not isinstance(scale, int):
        return False
    quantum = Decimal(1).scaleb(-scale)
    try:
        normalized = value.quantize(quantum)
    except InvalidOperation:
        return False
    if normalized != value:
        return False
    _, digits, exponent = normalized.as_tuple()
    if not isinstance(exponent, int):
        return False
    fraction_digits = max(-exponent, 0)
    integer_digits = max(len(digits) - fraction_digits, 0)
    return integer_digits <= precision - scale


def _invalid_value(column: str, row_number: int, data_type: dt.DataType) -> IngestionDataError:
    return IngestionDataError(
        f"Ingestion row {row_number} has an invalid value for column {column!r}; "
        f"expected {data_type}."
    )


__all__ = [
    "DEFAULT_FILE_MAX_BYTES",
    "FREE_DISK_SHARE",
    "MIN_FILE_BYTES",
    "Spool",
    "SpoolDiskFull",
    "SpoolFile",
    "SpoolPackage",
    "schema_fingerprint",
    "spool_resource",
]
