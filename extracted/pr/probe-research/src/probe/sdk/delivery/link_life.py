"""When a signed link is asked for again: at half the seconds the server says it works, so none is used near its end. A
server that signs in to its store with a cloud role gives links that die with its session, long before the usual time."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any


def get_renew_seconds(expires_in: Any) -> float:
    """Half of ``expires_in``; infinity when the server (an older one) names no end."""
    if isinstance(expires_in, bool) or not isinstance(expires_in, (int, float)):
        return math.inf
    return max(0.0, expires_in / 2)


@dataclass(frozen=True)
class LinkLife:
    """One answer's links, from the moment it came."""

    renew_at: float

    @classmethod
    def start(cls, expires_in: Any) -> LinkLife:
        return cls(time.monotonic() + get_renew_seconds(expires_in))

    def is_old(self) -> bool:
        return time.monotonic() >= self.renew_at
