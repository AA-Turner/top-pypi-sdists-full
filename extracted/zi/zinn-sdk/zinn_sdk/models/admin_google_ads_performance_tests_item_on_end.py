from enum import StrEnum


class AdminGoogleAdsPerformanceTestsItemOnEnd(StrEnum):
    PAUSE_IF_ZERO = "pause_if_zero"
    REVERT = "revert"
    VERDICT = "verdict"

    def __str__(self) -> str:
        return str(self.value)
