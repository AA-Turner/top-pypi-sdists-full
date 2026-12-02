from enum import StrEnum


class EmailMarketingCampaignWriteTemplate(StrEnum):
    BASIC = "basic"
    BLOCKS = "blocks"
    RAW = "raw"

    def __str__(self) -> str:
        return str(self.value)
