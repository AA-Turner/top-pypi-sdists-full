from enum import StrEnum


class ListAffiliateCommissionsState(StrEnum):
    APPROVED = "approved"
    PAID = "paid"
    PENDING = "pending"
    REVERSED = "reversed"

    def __str__(self) -> str:
        return str(self.value)
