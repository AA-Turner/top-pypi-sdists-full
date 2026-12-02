from enum import StrEnum


class SiteProDiscountState(StrEnum):
    ACTIVE = "active"
    AVAILABLE = "available"
    NOT_ELIGIBLE = "not_eligible"
    NOT_OFFERED = "not_offered"
    REDEEMED = "redeemed"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
