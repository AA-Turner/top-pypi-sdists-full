from enum import StrEnum


class AdsProductAnalyticsInRegion(StrEnum):
    EU = "eu"
    US = "us"

    def __str__(self) -> str:
        return str(self.value)
