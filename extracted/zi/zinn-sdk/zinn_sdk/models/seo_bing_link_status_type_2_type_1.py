from enum import StrEnum


class SeoBingLinkStatusType2Type1(StrEnum):
    ACTIVE = "active"
    NEEDS_RECONNECT = "needs_reconnect"

    def __str__(self) -> str:
        return str(self.value)
