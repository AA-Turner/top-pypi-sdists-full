from enum import StrEnum


class AddMarketplaceValuationRowBodyKind(StrEnum):
    ADJUSTMENT = "adjustment"
    BAND = "band"

    def __str__(self) -> str:
        return str(self.value)
