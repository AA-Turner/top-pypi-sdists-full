from enum import StrEnum


class ComputeAddonPurchaseStatus(StrEnum):
    ACTIVE = "active"
    CANCELLING = "cancelling"
    ENDED = "ended"

    def __str__(self) -> str:
        return str(self.value)
