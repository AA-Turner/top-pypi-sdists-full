from enum import StrEnum


class BoardEventSubscriptionCardVisibility(StrEnum):
    CLIENT = "client"
    INTERNAL = "internal"

    def __str__(self) -> str:
        return str(self.value)
