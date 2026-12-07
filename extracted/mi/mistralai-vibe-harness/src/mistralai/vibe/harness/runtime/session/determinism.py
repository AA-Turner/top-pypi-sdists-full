"""Host-supplied time and randomness recorded with Core commands."""

from typing import Protocol

from ...core import protocol as core_protocol


class DeterminismSource(Protocol):
    """Return values that the active host can reproduce during recovery."""

    def time_unix_ms(self) -> int: ...

    def next(self) -> core_protocol.DeterminismContext: ...


__all__ = ["DeterminismSource"]
