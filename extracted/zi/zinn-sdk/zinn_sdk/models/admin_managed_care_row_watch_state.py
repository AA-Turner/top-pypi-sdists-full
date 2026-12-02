from enum import StrEnum


class AdminManagedCareRowWatchState(StrEnum):
    NOT_CONNECTED = "not_connected"
    OK = "ok"
    REBOOT_REQUIRED = "reboot_required"
    SECURITY_PENDING = "security_pending"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
