from enum import StrEnum


class ServerUsageSource(StrEnum):
    CI_REPORT = "ci_report"
    METRICS = "metrics"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
