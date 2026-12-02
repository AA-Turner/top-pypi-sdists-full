from enum import StrEnum


class SubscriptionArrearsState(StrEnum):
    BEHIND = "behind"
    OWING = "owing"

    def __str__(self) -> str:
        return str(self.value)
