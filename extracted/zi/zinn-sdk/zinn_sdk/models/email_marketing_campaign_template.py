from enum import StrEnum


class EmailMarketingCampaignTemplate(StrEnum):
    BASIC = "basic"
    BLOCKS = "blocks"
    RAW = "raw"

    def __str__(self) -> str:
        return str(self.value)
