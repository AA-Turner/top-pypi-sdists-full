from enum import StrEnum


class EmailMarketingCampaignWriteSendTimeMode(StrEnum):
    NOW = "now"
    OPTIMISED = "optimised"

    def __str__(self) -> str:
        return str(self.value)
