from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from datetime import datetime
from enum import StrEnum
from functools import wraps
from typing import TYPE_CHECKING, ParamSpec, TypeVar, cast

if TYPE_CHECKING:
    from segmentstream._ingestion._snapshot import SnapshotObservation

import ibis
import ibis.expr.datatypes as dt

from segmentstream._ingestion._errors import IngestionDataError, IngestionDefinitionError

_RESOURCE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")

type IngestionRow = Mapping[str, object]
type ResourceSchema = ibis.Schema | Mapping[str, str | dt.DataType]

P = ParamSpec("P")
RowsT = TypeVar("RowsT", bound=Iterable[IngestionRow])


class SchemaEvolution(StrEnum):
    FREEZE = "freeze"
    ADDITIVE = "additive"


class IngestionResource:
    """A lazy, one-shot stream of rows with an explicit warehouse-neutral schema."""

    def __init__(
        self,
        *,
        name: str,
        schema: ibis.Schema,
        rows: Iterable[IngestionRow],
        primary_key: tuple[str, ...],
        schema_evolution: SchemaEvolution,
        replacement_scopes: tuple[Mapping[str, str | int], ...] = (),
    ) -> None:
        self.name = name
        self.schema = schema
        self.primary_key = primary_key
        self.schema_evolution = schema_evolution
        self.replacement_scopes = replacement_scopes
        self.retain_history = False
        self.extraction_started_at: datetime | None = None
        self.snapshot: SnapshotObservation | None = None
        self._rows = rows
        self._consumed = False
        self._closed = False
        self._iterator: Iterator[IngestionRow] | None = None

    def __iter__(self) -> Iterator[IngestionRow]:
        if self._consumed:
            raise IngestionDataError(
                f"Ingestion resource {self.name!r} cannot be consumed more than once."
            )
        self._consumed = True
        self._iterator = iter(self._rows)
        return self._iterator

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            close_iterator(self._iterator if self._iterator is not None else self._rows)


def close_iterator(iterator: object) -> None:
    """Release an owned stream without hiding the failure that triggered cleanup."""
    close = getattr(iterator, "close", None)
    if callable(close):
        failing = sys.exception() is not None
        try:
            close()
        except BaseException:
            if not failing:
                raise


def resource(
    *,
    schema: ResourceSchema,
    name: str | None = None,
    primary_key: Sequence[str] = (),
    schema_evolution: SchemaEvolution = SchemaEvolution.ADDITIVE,
) -> Callable[[Callable[P, RowsT]], Callable[P, IngestionResource]]:
    """Declare a lazy SegmentStream ingestion resource factory."""

    normalized_schema = _normalize_schema(schema)
    normalized_key = _normalize_primary_key(primary_key, normalized_schema)
    if not isinstance(schema_evolution, SchemaEvolution):
        raise IngestionDefinitionError(
            "An ingestion resource schema-evolution policy must be a SchemaEvolution value."
        )

    def decorate(function: Callable[P, RowsT]) -> Callable[P, IngestionResource]:
        resource_name = function.__name__ if name is None else name
        _require_resource_name(resource_name)

        @wraps(function)
        def create(*args: P.args, **kwargs: P.kwargs) -> IngestionResource:
            rows = function(*args, **kwargs)
            if not isinstance(rows, Iterable):
                raise IngestionDataError(
                    f"Ingestion resource {resource_name!r} did not return an iterable."
                )
            return IngestionResource(
                name=resource_name,
                schema=normalized_schema,
                rows=cast(Iterable[IngestionRow], rows),
                primary_key=normalized_key,
                schema_evolution=schema_evolution,
            )

        return create

    return decorate


def _normalize_schema(schema: ResourceSchema) -> ibis.Schema:
    try:
        value = ibis.schema(schema)
    except Exception as error:
        raise IngestionDefinitionError("The ingestion resource schema is invalid.") from error
    if not value:
        raise IngestionDefinitionError("An ingestion resource schema cannot be empty.")

    normalized: dict[str, dt.DataType] = {}
    for column, data_type in value.items():
        if _RESOURCE_NAME.fullmatch(column) is None:
            raise IngestionDefinitionError(
                f"Ingestion column {column!r} must be a valid warehouse identifier."
            )
        normalized[column] = _normalize_data_type(column, data_type)
    folded_columns = [column.casefold() for column in normalized]
    if len(folded_columns) != len(set(folded_columns)):
        raise IngestionDefinitionError(
            "Ingestion column names must be unique without regard to letter case."
        )
    return ibis.schema(normalized)


def _normalize_data_type(column: str, data_type: dt.DataType) -> dt.DataType:
    nullable = data_type.nullable
    if isinstance(data_type, dt.Array):
        return _normalize_array(column, data_type)
    if data_type.is_boolean():
        return dt.Boolean(nullable=nullable)
    if data_type.is_integer():
        return dt.Int64(nullable=nullable)
    if data_type.is_floating():
        return dt.Float64(nullable=nullable)
    if data_type.is_decimal():
        return _normalize_decimal(column, data_type)
    if data_type.is_string():
        return dt.String(nullable=nullable)
    if data_type.is_date():
        return dt.Date(nullable=nullable)
    if data_type.is_timestamp():
        return _normalize_timestamp(column, data_type)
    if data_type.is_json():
        return dt.JSON(nullable=nullable)
    raise IngestionDefinitionError(f"Ingestion column {column!r} has unsupported type {data_type}.")


def _normalize_array(column: str, data_type: dt.Array) -> dt.Array:
    if isinstance(data_type.value_type, dt.Array):
        raise IngestionDefinitionError(f"Ingestion column {column!r} cannot use nested arrays.")
    element = _normalize_data_type(f"{column}[]", data_type.value_type)
    return dt.Array(element.copy(nullable=False), nullable=data_type.nullable)


def _normalize_decimal(column: str, data_type: dt.Decimal) -> dt.Decimal:
    if data_type.precision is None or data_type.scale is None:
        raise IngestionDefinitionError(
            f"Decimal ingestion column {column!r} must declare precision and scale."
        )
    return data_type


def _normalize_timestamp(column: str, data_type: dt.Timestamp) -> dt.Timestamp:
    if data_type.timezone not in {None, "UTC"}:
        raise IngestionDefinitionError(
            f"Timestamp ingestion column {column!r} must use UTC timezone."
        )
    return dt.Timestamp(timezone="UTC", nullable=data_type.nullable)


def _normalize_primary_key(
    primary_key: Sequence[str],
    schema: ibis.Schema,
) -> tuple[str, ...]:
    if isinstance(primary_key, str):
        raise IngestionDefinitionError(
            "An ingestion primary key must be a sequence of column names, not one string."
        )
    normalized = tuple(primary_key)
    if not all(isinstance(column, str) for column in normalized):
        raise IngestionDefinitionError("Ingestion primary-key columns must all be strings.")
    if len(normalized) != len(set(normalized)):
        raise IngestionDefinitionError("Ingestion primary-key columns must be unique.")
    missing = [column for column in normalized if column not in schema]
    if missing:
        raise IngestionDefinitionError(
            "Ingestion primary-key columns are missing from the schema: " + ", ".join(missing)
        )
    json_columns = [column for column in normalized if schema[column].is_json()]
    if json_columns:
        raise IngestionDefinitionError(
            "Ingestion primary-key columns cannot use JSON type: " + ", ".join(json_columns)
        )
    array_columns = [column for column in normalized if schema[column].is_array()]
    if array_columns:
        raise IngestionDefinitionError(
            "Ingestion primary-key columns cannot use array type: " + ", ".join(array_columns)
        )
    return normalized


def _require_resource_name(value: str) -> None:
    if not isinstance(value, str) or _RESOURCE_NAME.fullmatch(value) is None:
        raise IngestionDefinitionError(
            "An ingestion resource name must start with a letter or underscore and contain "
            "only letters, digits, and underscores."
        )


__all__ = [
    "IngestionResource",
    "IngestionRow",
    "ResourceSchema",
    "SchemaEvolution",
    "resource",
]
