from enum import StrEnum


class EgressProxyStatus(StrEnum):
    DEAD = "dead"
    DEGRADED = "degraded"
    HEALTHY = "healthy"

    def __str__(self) -> str:
        return str(self.value)
