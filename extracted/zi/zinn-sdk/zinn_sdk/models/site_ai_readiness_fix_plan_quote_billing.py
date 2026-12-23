from enum import StrEnum


class SiteAiReadinessFixPlanQuoteBilling(StrEnum):
    ACTUAL_USAGE = "actual_usage"

    def __str__(self) -> str:
        return str(self.value)
