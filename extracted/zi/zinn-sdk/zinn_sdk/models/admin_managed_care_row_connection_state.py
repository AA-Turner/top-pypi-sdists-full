from enum import StrEnum


class AdminManagedCareRowConnectionState(StrEnum):
    CONNECTED = "connected"
    CONNECTING = "connecting"
    FAILED = "failed"
    NOT_CONNECTED = "not_connected"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
