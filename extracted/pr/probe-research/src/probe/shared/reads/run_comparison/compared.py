"""The pieces every part of a comparison is made of: a run, and one compared thing with its value in each run."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..status_labels import get_run_label


class RunsNotComparable(ValueError):
    """The runs asked for are too few, too many, or the same one twice."""


@dataclass(frozen=True)
class ComparedRun:
    """One run, and what `GET /v1/runs/{ref}/reproduce` said of it."""

    id: str
    #: How the answer names it: its petname, or its id when it has none.
    label: str
    name: str | None
    status: str | None
    record: dict[str, Any] = field(repr=False)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> ComparedRun:
        run = record.get("run") or {}
        return cls(id=str(run.get("id")), label=str(run.get("slug") or run.get("id")), name=run.get("name"),
                   status=run.get("status"), record=record)

    @property
    def fields(self) -> dict[str, Any]:
        """The run's own row, as `probe run get` prints it: what is hidden there is hidden here."""
        return self.record.get("run") or {}

    @property
    def status_label(self) -> str | None:
        """The word people read for its status."""
        return get_run_label(self.fields) if self.status else None

    def get_dict(self, *path: str) -> dict[str, Any]:
        """The dict at `path` of the record, empty when any part of it is absent."""
        found: Any = self.record
        for key in path:
            found = found.get(key) if isinstance(found, dict) else None
        return found if isinstance(found, dict) else {}


@dataclass(frozen=True)
class ComparedRow:
    """One setting, number or piece of data: its value in each run, in the order the runs were named."""

    name: str
    values: list[Any]
    #: Run label -> why its value is null, in words (`not set`, `not logged`): a null alone could be the value itself.
    missing: dict[str, str]
    #: None: what is stored cannot say.
    is_same: bool | None
    detail: str | None = None


def to_key(value: Any) -> Any:
    """`value` as something equal only to the same value: 1 is 1.0, but not True or "1"."""
    if isinstance(value, bool) or value is None:
        return (type(value).__name__, value)
    if isinstance(value, (int, float)):
        return ("number", value)
    if isinstance(value, dict):
        return ("dict", frozenset((key, to_key(item)) for key, item in value.items()))
    if isinstance(value, list):
        return ("list", tuple(to_key(item) for item in value))
    return (type(value).__name__, value)


def is_all_same(values: list[Any]) -> bool:
    return len({to_key(value) for value in values}) <= 1
