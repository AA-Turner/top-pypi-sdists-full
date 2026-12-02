from enum import StrEnum


class AdsNextCountryReadingType1Basis(StrEnum):
    BILLING = "billing"
    PRODUCT = "product"

    def __str__(self) -> str:
        return str(self.value)
