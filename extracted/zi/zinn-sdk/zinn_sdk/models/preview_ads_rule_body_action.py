from enum import StrEnum


class PreviewAdsRuleBodyAction(StrEnum):
    BUDGET_DOWN = "budget_down"
    BUDGET_UP = "budget_up"
    NOTIFY = "notify"
    PAUSE_CAMPAIGN = "pause_campaign"

    def __str__(self) -> str:
        return str(self.value)
