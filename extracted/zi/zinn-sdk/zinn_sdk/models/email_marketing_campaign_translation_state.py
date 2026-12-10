from enum import StrEnum


class EmailMarketingCampaignTranslationState(StrEnum):
    CURRENT = "current"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
