from enum import StrEnum


class AdsProductAnalyticsStagesItem(StrEnum):
    ACTIVATED = "activated"
    RETAINED30 = "retained30"
    RETAINED7 = "retained7"
    SIGNUP = "signup"
    UPGRADED = "upgraded"

    def __str__(self) -> str:
        return str(self.value)
