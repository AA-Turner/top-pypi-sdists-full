from enum import StrEnum


class XeroConnectionStatus(StrEnum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    NEEDS_RECONNECT = "needs_reconnect"
    NOT_CONNECTED = "not_connected"

    def __str__(self) -> str:
        return str(self.value)
