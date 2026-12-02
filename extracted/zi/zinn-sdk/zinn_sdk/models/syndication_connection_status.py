from enum import StrEnum


class SyndicationConnectionStatus(StrEnum):
    ERROR = "error"
    NEEDS_RECONNECT = "needs_reconnect"
    READY = "ready"
    UNVERIFIED = "unverified"

    def __str__(self) -> str:
        return str(self.value)
