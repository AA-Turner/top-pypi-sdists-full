from enum import StrEnum


class MarketplaceListingFeesBanding(StrEnum):
    MARGINAL = "marginal"
    VALUE_0 = ""
    WHOLE_DEAL = "whole_deal"

    def __str__(self) -> str:
        return str(self.value)
