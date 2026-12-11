from enum import StrEnum


class SeoAutopilotSubscriptionPlan(StrEnum):
    AI_VISIBILITY = "ai_visibility"
    GROWTH = "growth"
    MONITOR = "monitor"
    PRO = "pro"
    STARTER = "starter"

    def __str__(self) -> str:
        return str(self.value)
