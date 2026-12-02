from enum import StrEnum


class SupportRecommendationKind(StrEnum):
    CUSTOMER_ACTION = "customer_action"
    FIX_APPLIED = "fix_applied"
    UPGRADE_PLAN = "upgrade_plan"

    def __str__(self) -> str:
        return str(self.value)
