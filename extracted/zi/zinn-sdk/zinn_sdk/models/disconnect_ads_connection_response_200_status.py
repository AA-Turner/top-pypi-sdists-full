from enum import StrEnum


class DisconnectAdsConnectionResponse200Status(StrEnum):
    DISCONNECTED = "disconnected"

    def __str__(self) -> str:
        return str(self.value)
