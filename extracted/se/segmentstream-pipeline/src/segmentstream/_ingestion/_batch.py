"""An explicitly selected replacement scope and its lazy, complete extract."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

import ibis

from segmentstream._ingestion._errors import IngestionDataError
from segmentstream._ingestion._resource import IngestionRow


@dataclass(frozen=True)
class IngestionBatch:
    rows: Iterable[IngestionRow]
    scopes: Sequence[Mapping[str, str | int]]

    def __post_init__(self) -> None:
        # Copy selection before extraction, so mutating a config or exhausting an
        # iterator cannot change which existing data the loader removes.
        if isinstance(self.scopes, (str, bytes, Mapping)) or not self.scopes:
            raise IngestionDataError("A scoped batch requires a non-empty scope selection.")
        if not all(isinstance(scope, Mapping) for scope in self.scopes):
            raise IngestionDataError("Each scope must be a column-to-value mapping.")
        object.__setattr__(self, "scopes", tuple(MappingProxyType(dict(s)) for s in self.scopes))


def validate_scopes(
    columns: tuple[str, ...],
    scopes: Sequence[Mapping[str, str | int]],
    schema: ibis.Schema,
) -> tuple[Mapping[str, str | int], ...]:
    if not columns or not scopes:
        raise IngestionDataError("Scoped ingestion requires replace_by and explicit scope values.")
    normalized = []
    seen = set()
    for scope in scopes:
        if set(scope) != set(columns):
            raise IngestionDataError("Scope columns must exactly match replace_by.")
        for column in columns:
            value = scope[column]
            dtype = schema[column]
            valid = (dtype.is_string() and type(value) is str) or (
                dtype.is_integer() and type(value) is int and -(2**63) <= value < 2**63
            )
            if not valid:
                raise IngestionDataError(f"Scope column {column!r} requires its declared type.")
        key = tuple(scope[column] for column in columns)
        if key in seen:
            raise IngestionDataError("Scope selection contains duplicates.")
        seen.add(key)
        normalized.append(MappingProxyType(dict(scope)))
    return tuple(normalized)
