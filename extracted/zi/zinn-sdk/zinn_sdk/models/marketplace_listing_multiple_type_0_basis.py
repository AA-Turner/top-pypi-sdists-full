from enum import StrEnum


class MarketplaceListingMultipleType0Basis(StrEnum):
    DECLARED = "declared"
    SUPPLIED = "supplied"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
