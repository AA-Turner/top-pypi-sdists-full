from enum import StrEnum


class MarketplaceValuationEstimateInputsItemBasis(StrEnum):
    DECLARED = "declared"
    SUPPLIED = "supplied"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
