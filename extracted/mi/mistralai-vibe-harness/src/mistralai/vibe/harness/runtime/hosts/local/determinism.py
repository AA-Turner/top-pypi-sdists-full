"""Wall-clock and random determinism values for non-replayed local execution."""

import secrets
import time

from ....core import protocol as core_protocol
from ...session.determinism import DeterminismSource


class LocalDeterminismSource(DeterminismSource):
    """Produce fresh wall-clock and random values for non-replayed execution."""

    def time_unix_ms(self) -> int:
        return time.time_ns() // 1_000_000

    def next(self) -> core_protocol.DeterminismContext:
        return core_protocol.DeterminismContext(
            time_unix_ms=self.time_unix_ms(),
            random_seed=secrets.randbits(32),
        )


__all__ = ["LocalDeterminismSource"]
