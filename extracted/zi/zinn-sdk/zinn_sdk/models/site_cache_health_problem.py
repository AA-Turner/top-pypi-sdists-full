from enum import StrEnum


class SiteCacheHealthProblem(StrEnum):
    DISCONNECTED = "disconnected"
    EVICTING = "evicting"
    HIT_RATIO_LOW = "hit_ratio_low"
    MEMORY_FULL = "memory_full"

    def __str__(self) -> str:
        return str(self.value)
