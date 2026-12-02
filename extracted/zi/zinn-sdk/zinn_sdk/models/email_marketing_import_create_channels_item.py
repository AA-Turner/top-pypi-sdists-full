from enum import StrEnum


class EmailMarketingImportCreateChannelsItem(StrEnum):
    EMAIL = "email"
    SMS = "sms"
    WHATSAPP = "whatsapp"

    def __str__(self) -> str:
        return str(self.value)
