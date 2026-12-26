from enum import StrEnum


class NotificationConnectionKind(StrEnum):
    DISCORD = "discord"
    EMAIL = "email"
    PUSH = "push"
    SLACK = "slack"
    SMS = "sms"
    TELEGRAM = "telegram"
    WEBHOOK = "webhook"
    WHATSAPP = "whatsapp"

    def __str__(self) -> str:
        return str(self.value)
