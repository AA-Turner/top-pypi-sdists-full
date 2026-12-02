from enum import StrEnum


class MarketplacePayoutQueueRailPayoutMode(StrEnum):
    AUTOMATED = "automated"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
