from enum import StrEnum


class AffiliatePayoutMethodState(StrEnum):
    ACTIVE = "active"
    PENDING_CONFIRM = "pending_confirm"
    RETIRED = "retired"

    def __str__(self) -> str:
        return str(self.value)
