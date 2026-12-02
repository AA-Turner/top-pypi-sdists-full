from enum import StrEnum


class EmailMarketingCampaignSendTimeMode(StrEnum):
    NOW = "now"
    OPTIMISED = "optimised"

    def __str__(self) -> str:
        return str(self.value)
