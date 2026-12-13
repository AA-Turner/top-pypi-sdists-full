from enum import StrEnum


class SocialFeedMode(StrEnum):
    DRAFT = "draft"
    NOW = "now"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
