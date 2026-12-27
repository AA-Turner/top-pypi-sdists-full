from enum import StrEnum


class MarketplaceTrafficVerificationStatus(StrEnum):
    ACTIVE = "active"
    AWAITING_PROPERTY = "awaiting_property"
    DISCONNECTING = "disconnecting"
    NEEDS_RECONNECT = "needs_reconnect"
    NOT_CONNECTED = "not_connected"

    def __str__(self) -> str:
        return str(self.value)
