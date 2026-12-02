from enum import StrEnum


class AdminAdsConnectionStatus(StrEnum):
    ACTIVE = "active"
    DISCONNECTED = "disconnected"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
