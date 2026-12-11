from enum import StrEnum


class SeoLoyaltyBonusRowState(StrEnum):
    LOCKED = "locked"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
