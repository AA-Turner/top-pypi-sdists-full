from enum import StrEnum


class AdsAnalyticsMarkerChangeWho(StrEnum):
    YOU = "you"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
