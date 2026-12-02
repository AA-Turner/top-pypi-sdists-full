from enum import StrEnum


class AdsTrackingCheckStatus(StrEnum):
    GAP = "gap"
    NO_SOURCE = "no_source"
    OK = "ok"
    TOO_FEW = "too_few"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
