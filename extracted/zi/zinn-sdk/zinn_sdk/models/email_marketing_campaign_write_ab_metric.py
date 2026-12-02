from enum import StrEnum


class EmailMarketingCampaignWriteAbMetric(StrEnum):
    CLICKS = "clicks"
    OPENS = "opens"

    def __str__(self) -> str:
        return str(self.value)
