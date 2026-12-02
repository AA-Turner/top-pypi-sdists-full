from enum import StrEnum


class AdminGoogleAdsPerformanceOwnerDecisionsItemStatus(StrEnum):
    ACTIVE = "active"
    AWAITING = "awaiting"
    ENDED = "ended"

    def __str__(self) -> str:
        return str(self.value)
