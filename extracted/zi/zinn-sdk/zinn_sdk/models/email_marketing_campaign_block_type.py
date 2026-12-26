from enum import StrEnum


class EmailMarketingCampaignBlockType(StrEnum):
    BUTTON = "button"
    COLUMNS = "columns"
    DIVIDER = "divider"
    FOOTER = "footer"
    HEADING = "heading"
    HTML = "html"
    IMAGE = "image"
    SOCIAL = "social"
    SPACER = "spacer"
    TEXT = "text"
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)
