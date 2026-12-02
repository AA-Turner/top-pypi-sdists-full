from enum import StrEnum


class PlatformStatusVerdict(StrEnum):
    DEGRADED = "degraded"
    DOWN = "down"
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
