from enum import StrEnum


class RefundRequestStatus(StrEnum):
    APPROVED = "approved"
    AUTO_APPROVED = "auto_approved"
    PENDING = "pending"
    REJECTED = "rejected"

    def __str__(self) -> str:
        return str(self.value)
