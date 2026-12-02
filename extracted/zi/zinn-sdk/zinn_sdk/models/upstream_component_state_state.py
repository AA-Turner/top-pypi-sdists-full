from enum import StrEnum


class UpstreamComponentStateState(StrEnum):
    DEGRADED = "degraded"
    MAINTENANCE = "maintenance"
    OPERATIONAL = "operational"
    OUTAGE = "outage"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
