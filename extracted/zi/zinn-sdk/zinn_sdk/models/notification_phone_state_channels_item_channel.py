from enum import StrEnum


class NotificationPhoneStateChannelsItemChannel(StrEnum):
    SMS = "sms"
    WHATSAPP = "whatsapp"

    def __str__(self) -> str:
        return str(self.value)
