from enum import StrEnum


class ComputeAddonPurchaseInterval(StrEnum):
    MONTHLY = "monthly"
    YEARLY = "yearly"

    def __str__(self) -> str:
        return str(self.value)
