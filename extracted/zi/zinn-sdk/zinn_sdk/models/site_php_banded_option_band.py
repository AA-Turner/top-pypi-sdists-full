from enum import StrEnum


class SitePhpBandedOptionBand(StrEnum):
    CAPPED = "capped"
    FREE = "free"

    def __str__(self) -> str:
        return str(self.value)
