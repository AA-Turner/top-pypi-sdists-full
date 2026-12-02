from enum import StrEnum


class AdsBudgetDecisionStatus(StrEnum):
    ACTIVE = "active"
    AWAITING = "awaiting"
    ENDED = "ended"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
