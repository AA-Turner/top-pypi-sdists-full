from enum import StrEnum


class ChatSettingsTransferResultWaitingForPremiumItem(StrEnum):
    BUSINESS_HOURS = "business_hours"
    HIDE_BRANDING = "hide_branding"
    LOGO = "logo"

    def __str__(self) -> str:
        return str(self.value)
