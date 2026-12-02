from enum import StrEnum


class ProviderAccountStatus(StrEnum):
    DEAD = "dead"
    DEGRADED = "degraded"
    HEALTHY = "healthy"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
