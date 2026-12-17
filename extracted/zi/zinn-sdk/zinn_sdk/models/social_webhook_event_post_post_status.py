from enum import StrEnum


class SocialWebhookEventPostPostStatus(StrEnum):
    FAILED = "failed"
    NEEDS_RECONNECT = "needs_reconnect"
    POSTED = "posted"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
