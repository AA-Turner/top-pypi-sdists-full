from enum import StrEnum


class EmailMarketingCampaignBlockType(StrEnum):
    BUTTON = "button"
    DIVIDER = "divider"
    HEADING = "heading"
    IMAGE = "image"
    SPACER = "spacer"
    TEXT = "text"

    def __str__(self) -> str:
        return str(self.value)
