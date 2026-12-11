from enum import StrEnum


class SocialPostCreateMode(StrEnum):
    DRAFT = "draft"
    NOW = "now"
    QUEUE = "queue"
    SCHEDULE = "schedule"

    def __str__(self) -> str:
        return str(self.value)
