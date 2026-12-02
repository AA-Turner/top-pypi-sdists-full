from enum import StrEnum


class VisibilityPlanRankCheckCadenceType0Reason(StrEnum):
    BUDGET_REACHED = "budget_reached"
    PLAN_INCLUDED = "plan_included"
    TIER_DAILY = "tier_daily"
    TIER_WEEKLY = "tier_weekly"

    def __str__(self) -> str:
        return str(self.value)
