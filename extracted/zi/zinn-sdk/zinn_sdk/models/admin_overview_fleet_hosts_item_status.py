from enum import StrEnum


class AdminOverviewFleetHostsItemStatus(StrEnum):
    DEGRADED = "degraded"
    DRAINING = "draining"
    HEALTHY = "healthy"
    NEVER_CONNECTED = "never_connected"
    OFFLINE = "offline"

    def __str__(self) -> str:
        return str(self.value)
