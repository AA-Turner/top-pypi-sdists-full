from enum import StrEnum


class SocialWebhookEventConnectionConnectionStatus(StrEnum):
    NEEDS_RECONNECT = "needs_reconnect"

    def __str__(self) -> str:
        return str(self.value)
