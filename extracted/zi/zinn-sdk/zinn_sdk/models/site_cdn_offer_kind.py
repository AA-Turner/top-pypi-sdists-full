from enum import StrEnum


class SiteCdnOfferKind(StrEnum):
    BYO = "byo"
    FLAT = "flat"
    INCLUDED = "included"
    METERED = "metered"

    def __str__(self) -> str:
        return str(self.value)
