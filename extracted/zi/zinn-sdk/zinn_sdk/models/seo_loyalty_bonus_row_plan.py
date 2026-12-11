from enum import StrEnum


class SeoLoyaltyBonusRowPlan(StrEnum):
    GROWTH = "growth"
    PRO = "pro"
    STARTER = "starter"

    def __str__(self) -> str:
        return str(self.value)
