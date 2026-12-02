from enum import StrEnum


class FleetWorkerStatus(StrEnum):
    DEGRADED = "degraded"
    DRAINING = "draining"
    HEALTHY = "healthy"
    OFFLINE = "offline"

    def __str__(self) -> str:
        return str(self.value)
