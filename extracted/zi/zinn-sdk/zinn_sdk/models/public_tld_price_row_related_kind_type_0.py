from enum import StrEnum


class PublicTldPriceRowRelatedKindType0(StrEnum):
    BRAND_PROTECTION = "brand_protection"
    POPULAR = "popular"
    REGIONAL = "regional"
    SIMILAR = "similar"

    def __str__(self) -> str:
        return str(self.value)
