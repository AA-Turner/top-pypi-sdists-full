from enum import StrEnum


class ContentPostStatus(StrEnum):
    DRAFT = "draft"
    READY = "ready"

    def __str__(self) -> str:
        return str(self.value)
