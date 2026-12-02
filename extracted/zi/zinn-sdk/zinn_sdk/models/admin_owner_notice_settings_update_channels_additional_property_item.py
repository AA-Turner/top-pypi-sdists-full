from enum import StrEnum


class AdminOwnerNoticeSettingsUpdateChannelsAdditionalPropertyItem(StrEnum):
    EMAIL = "email"
    SLACK = "slack"
    TELEGRAM = "telegram"

    def __str__(self) -> str:
        return str(self.value)
