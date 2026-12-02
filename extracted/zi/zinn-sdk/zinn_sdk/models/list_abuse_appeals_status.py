from enum import StrEnum


class ListAbuseAppealsStatus(StrEnum):
    ALL = "all"
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"

    def __str__(self) -> str:
        return str(self.value)
