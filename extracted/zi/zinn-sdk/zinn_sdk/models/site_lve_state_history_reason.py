from enum import StrEnum


class SiteLveStateHistoryReason(StrEnum):
    METRICS_UNAVAILABLE = "metrics_unavailable"
    NO_SAMPLES = "no_samples"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
