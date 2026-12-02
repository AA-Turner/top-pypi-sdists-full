from enum import StrEnum


class SeoDataAccountStatus(StrEnum):
    ACTIVE = "active"
    REJECTED = "rejected"
    REMOVED = "removed"

    def __str__(self) -> str:
        return str(self.value)
