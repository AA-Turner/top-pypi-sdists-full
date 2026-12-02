from enum import StrEnum


class AdsAnalyticsTruthGapVerdict(StrEnum):
    MATCHES = "matches"
    MISSED = "missed"
    NONE = "none"
    OVERCOUNTED = "overcounted"
    TOO_FEW = "too_few"

    def __str__(self) -> str:
        return str(self.value)
