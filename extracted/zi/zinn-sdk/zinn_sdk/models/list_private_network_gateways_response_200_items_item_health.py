from enum import StrEnum


class ListPrivateNetworkGatewaysResponse200ItemsItemHealth(StrEnum):
    FAILING = "failing"
    HEALTHY = "healthy"
    NEVER_REACHED = "never_reached"
    RETIRED = "retired"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
