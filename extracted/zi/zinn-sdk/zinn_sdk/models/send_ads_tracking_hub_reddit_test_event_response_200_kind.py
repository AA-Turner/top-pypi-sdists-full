from enum import StrEnum


class SendAdsTrackingHubRedditTestEventResponse200Kind(StrEnum):
    LEAD = "lead"
    PURCHASE = "purchase"

    def __str__(self) -> str:
        return str(self.value)
