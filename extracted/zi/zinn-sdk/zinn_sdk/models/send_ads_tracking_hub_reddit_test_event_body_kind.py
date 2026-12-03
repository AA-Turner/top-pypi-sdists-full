from enum import StrEnum


class SendAdsTrackingHubRedditTestEventBodyKind(StrEnum):
    LEAD = "lead"
    PURCHASE = "purchase"

    def __str__(self) -> str:
        return str(self.value)
