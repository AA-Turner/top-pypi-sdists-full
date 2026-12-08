from enum import StrEnum


class Usage(StrEnum):
    live = "live"
    internal = "internal"
    testing = "testing"

    def permits(self, other: "Usage") -> bool:
        return _USAGE_RANK[other] <= _USAGE_RANK[self]


_USAGE_RANK: dict[Usage, int] = {
    Usage.live: 0,
    Usage.internal: 1,
    Usage.testing: 2,
}
