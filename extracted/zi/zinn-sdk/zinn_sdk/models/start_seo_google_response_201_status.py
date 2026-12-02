from enum import StrEnum


class StartSeoGoogleResponse201Status(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
