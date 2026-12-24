from enum import StrEnum


class EmailMarketingColdSoldBoxState(StrEnum):
    DELETED = "deleted"
    HELD = "held"
    LIVE = "live"
    PAID = "paid"
    PAUSED = "paused"
    REFUNDED = "refunded"

    def __str__(self) -> str:
        return str(self.value)
