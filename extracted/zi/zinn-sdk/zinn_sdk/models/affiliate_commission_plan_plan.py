from enum import StrEnum


class AffiliateCommissionPlanPlan(StrEnum):
    LIFETIME = "lifetime"
    RECURRING_12M = "recurring_12m"

    def __str__(self) -> str:
        return str(self.value)
