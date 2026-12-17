from enum import StrEnum


class SocialWebhookEventName(StrEnum):
    CONNECTION_NEEDS_RECONNECT = "connection.needs_reconnect"
    POST_FAILED = "post.failed"
    POST_PUBLISHED = "post.published"
    POST_SCHEDULED = "post.scheduled"

    def __str__(self) -> str:
        return str(self.value)
