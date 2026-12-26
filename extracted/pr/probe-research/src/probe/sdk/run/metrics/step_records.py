"""StepRecords: what this handle sent to each step's record. The server replaces a record whole, so a repeat write sends
the union of what came before."""

from __future__ import annotations

import itertools
from typing import Any

#: How many steps' records one run remembers, the last used ones, so memory stays flat over a long run.
REMEMBERED_STEPS = 64


class StepRecord:
    """One step's name and attributes, as last sent."""

    __slots__ = ("name", "attributes", "last_use")

    def __init__(self) -> None:
        self.name: str | None = None
        self.attributes: dict[str, Any] = {}
        self.last_use = 0

    def is_as_sent(self, name: str | None, attributes: dict[str, Any]) -> bool:
        """False when another call added to it since: what this one sent then lacks that, and goes again."""
        now = self.attributes
        return (name == self.name and now.keys() == attributes.keys()
                and all(now.get(key) is value for key, value in attributes.items()))  # fmt: skip


class StepRecords:
    """The last used records by step. No lock: each change is one C call, so a signal handler or a thread that logs at
    the same step in between adds to the record, and whoever writes last sends both."""

    def __init__(self) -> None:
        self._records: dict[int, StepRecord] = {}
        self._uses = itertools.count()

    def replace(self, step: int, name: str | None, attributes: Any) -> None:
        """`Run.step()`: its name and attributes stand for the whole record."""
        record = self._get_record(step)
        record.name, record.attributes = name, dict(attributes) if isinstance(attributes, dict) else {}

    def add(self, step: int, attributes: dict[str, Any]) -> StepRecord:
        """`Run.log()`: ``attributes`` on top of what the record already holds."""
        record = self._get_record(step)
        while True:
            held = record.attributes
            held.update(attributes)
            if record.attributes is held:  # else a `replace` came in between, and it must hold these too
                return record

    def _get_record(self, step: int) -> StepRecord:
        record = self._records.setdefault(step, StepRecord())
        record.last_use = next(self._uses)
        if len(self._records) > REMEMBERED_STEPS:
            by_use = sorted(list(self._records.items()), key=lambda item: item[1].last_use)
            for old, _ in by_use[:-REMEMBERED_STEPS]:
                self._records.pop(old, None)
        return record
