from enum import StrEnum


class AdsAnalyticsRowDevice(StrEnum):
    DESKTOP = "desktop"
    MOBILE = "mobile"
    OTHER = "other"
    TABLET = "tablet"
    TV = "tv"

    def __str__(self) -> str:
        return str(self.value)
