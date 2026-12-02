from enum import StrEnum


class AdminGoogleAdsPerformanceOwnerDecisionsItemVerdict(StrEnum):
    KEEP = "keep"
    STOP = "stop"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
