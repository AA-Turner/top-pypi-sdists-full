from enum import StrEnum


class SocialStockAttributionLicence(StrEnum):
    CC0 = "cc0"
    CC_BY = "cc-by"
    CC_BY_SA = "cc-by-sa"
    PD = "pd"
    PIXABAY = "pixabay"

    def __str__(self) -> str:
        return str(self.value)
