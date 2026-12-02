from enum import StrEnum


class SubscriptionKind(StrEnum):
    ITEM = "item"
    PLAN = "plan"

    def __str__(self) -> str:
        return str(self.value)
