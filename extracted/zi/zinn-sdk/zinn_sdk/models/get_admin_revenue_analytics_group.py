from enum import StrEnum


class GetAdminRevenueAnalyticsGroup(StrEnum):
    CHANNEL = "channel"
    COUNTRY = "country"
    LINE = "line"
    PLAN = "plan"
    TOTAL = "total"

    def __str__(self) -> str:
        return str(self.value)
