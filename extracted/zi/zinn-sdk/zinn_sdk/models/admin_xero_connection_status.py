from enum import StrEnum


class AdminXeroConnectionStatus(StrEnum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    NEEDS_RECONNECT = "needs_reconnect"

    def __str__(self) -> str:
        return str(self.value)
