from enum import StrEnum


class EmailMarketingCampaignTranslationsLocalesItemState(StrEnum):
    CURRENT = "current"
    MISSING = "missing"
    STALE = "stale"

    def __str__(self) -> str:
        return str(self.value)
