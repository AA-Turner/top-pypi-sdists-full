from enum import StrEnum


class AdsAnalyticsMarkerGoogleChangeActor(StrEnum):
    AUTO_APPLY = "auto_apply"
    GOOGLE = "google"
    RECOMMENDATION = "recommendation"

    def __str__(self) -> str:
        return str(self.value)
