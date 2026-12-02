from enum import StrEnum


class AdsInsightReadingType0Kind(StrEnum):
    LADDER = "ladder"
    MISSED = "missed"
    PACING = "pacing"
    SHARE = "share"
    TRACKING = "tracking"

    def __str__(self) -> str:
        return str(self.value)
