from enum import StrEnum


class SeoChecklistItemState(StrEnum):
    DISMISSED = "dismissed"
    OPEN = "open"
    SUBMITTED = "submitted"
    VERIFIED = "verified"

    def __str__(self) -> str:
        return str(self.value)
