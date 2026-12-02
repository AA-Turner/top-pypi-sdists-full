from enum import StrEnum


class CampaignTemplateInputChannelsItem(StrEnum):
    EMAIL = "email"
    IN_APP = "in_app"
    SLACK = "slack"
    TELEGRAM = "telegram"

    def __str__(self) -> str:
        return str(self.value)
