from enum import StrEnum


class ListAdsTrackingEventsNetwork(StrEnum):
    AMAZON = "amazon"
    GOOGLE = "google"
    LINKEDIN = "linkedin"
    META = "meta"
    MICROSOFT = "microsoft"
    PINTEREST = "pinterest"
    TIKTOK = "tiktok"
    X = "x"

    def __str__(self) -> str:
        return str(self.value)
