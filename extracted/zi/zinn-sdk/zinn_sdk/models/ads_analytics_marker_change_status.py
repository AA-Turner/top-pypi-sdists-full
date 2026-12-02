from enum import StrEnum


class AdsAnalyticsMarkerChangeStatus(StrEnum):
    APPLIED = "applied"
    UNDONE = "undone"

    def __str__(self) -> str:
        return str(self.value)
