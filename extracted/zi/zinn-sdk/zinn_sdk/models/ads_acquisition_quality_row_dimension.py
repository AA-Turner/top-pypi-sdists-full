from enum import StrEnum


class AdsAcquisitionQualityRowDimension(StrEnum):
    AD_GROUP = "ad_group"
    COUNTRY = "country"
    KEYWORD = "keyword"

    def __str__(self) -> str:
        return str(self.value)
