from enum import StrEnum


class BrandSerpQuoteUnit(StrEnum):
    BRAND_SERP_CHECK = "brand_serp_check"

    def __str__(self) -> str:
        return str(self.value)
