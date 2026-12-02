from enum import StrEnum


class MarketplacePayoutCeilingsUpdateRailsItemPayoutMode(StrEnum):
    AUTOMATED = "automated"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
