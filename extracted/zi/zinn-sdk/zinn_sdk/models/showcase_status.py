from enum import StrEnum


class ShowcaseStatus(StrEnum):
    APPROVED = "approved"
    PENDING = "pending"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
