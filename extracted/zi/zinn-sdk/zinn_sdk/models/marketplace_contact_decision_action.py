from enum import StrEnum


class MarketplaceContactDecisionAction(StrEnum):
    ALLOW = "allow"
    FLAG = "flag"
    HOLD = "hold"
    MASK = "mask"
    NUDGE = "nudge"

    def __str__(self) -> str:
        return str(self.value)
