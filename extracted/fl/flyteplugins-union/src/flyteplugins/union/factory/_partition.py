"""``factory.partition(dim)``: pass the partition value being built to a task parameter."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class PartitionValue:
    """A task argument that receives the partition value of the instance being built."""

    dim: str

    def to_dict(self) -> Dict[str, Any]:
        return {"partition": self.dim}


def partition(dim: str) -> PartitionValue:
    """Pass the instance's value of ``dim`` to a task parameter.

    ``factory.build("events").using(clean, raw=raw_events, day=factory.partition("date"))``
    calls ``clean`` with ``day`` set to the date being built. A parameter that is left unset
    and has the same name as a dimension receives that dimension's value without this.
    """
    return PartitionValue(dim=dim)
