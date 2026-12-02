from enum import StrEnum


class ConnectedServerState(StrEnum):
    AWAITING_INSTALL = "awaiting_install"
    CONNECTED = "connected"
    EXPIRED = "expired"
    REFUSED = "refused"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
