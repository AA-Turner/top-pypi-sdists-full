from enum import StrEnum


class AdsBudgetMoveOptionDonorReason(StrEnum):
    LOW_RETURN = "low_return"
    RANK_LIMITED = "rank_limited"
    UNDER_SPENDING = "under_spending"

    def __str__(self) -> str:
        return str(self.value)
