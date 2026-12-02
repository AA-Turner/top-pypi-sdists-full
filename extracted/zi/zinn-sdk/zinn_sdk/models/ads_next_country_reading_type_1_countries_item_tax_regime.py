from enum import StrEnum


class AdsNextCountryReadingType1CountriesItemTaxRegime(StrEnum):
    EU_OSS = "eu_oss"
    OUTSIDE = "outside"
    UK = "uk"

    def __str__(self) -> str:
        return str(self.value)
