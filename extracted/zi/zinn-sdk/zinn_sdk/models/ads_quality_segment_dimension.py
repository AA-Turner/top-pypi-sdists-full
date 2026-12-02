from enum import StrEnum


class AdsQualitySegmentDimension(StrEnum):
    COUNTRY = "country"
    DEVICE = "device"
    KEYWORD = "keyword"
    TERM = "term"

    def __str__(self) -> str:
        return str(self.value)
