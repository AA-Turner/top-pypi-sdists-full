from enum import StrEnum


class DemoBudgetReportLimit(StrEnum):
    DAY_CALLS = "day_calls"
    DAY_COUNT = "day_count"
    DAY_USD = "day_usd"
    MONTH_REQUESTS = "month_requests"
    MONTH_USD = "month_usd"
    OPS_DAY_CALLS = "ops_day_calls"
    OPS_DAY_USD = "ops_day_usd"
    VISITOR_MONTH_USD = "visitor_month_usd"

    def __str__(self) -> str:
        return str(self.value)
