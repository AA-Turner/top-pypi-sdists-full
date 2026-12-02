from enum import StrEnum


class BoardEventSubscriptionWriteCardVisibility(StrEnum):
    CLIENT = "client"
    INTERNAL = "internal"

    def __str__(self) -> str:
        return str(self.value)
