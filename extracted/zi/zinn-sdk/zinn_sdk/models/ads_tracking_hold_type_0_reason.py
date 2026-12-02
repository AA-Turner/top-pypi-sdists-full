from enum import StrEnum


class AdsTrackingHoldType0Reason(StrEnum):
    TRACKINGUNREADABLE = "trackingUnreadable"
    TRACKINGUNRELIABLE = "trackingUnreliable"

    def __str__(self) -> str:
        return str(self.value)
