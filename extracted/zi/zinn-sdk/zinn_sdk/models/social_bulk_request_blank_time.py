from enum import StrEnum


class SocialBulkRequestBlankTime(StrEnum):
    DRAFT = "draft"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
