from enum import StrEnum


class EmailMarketingCampaignBlockAlign(StrEnum):
    CENTER = "center"
    START = "start"

    def __str__(self) -> str:
        return str(self.value)
