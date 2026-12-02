from enum import StrEnum


class DevRequestStatus(StrEnum):
    APPROVED = "approved"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    DECLINED = "declined"
    ESTIMATED = "estimated"
    IN_PROGRESS = "in_progress"
    READY_FOR_CHECK = "ready_for_check"
    SUBMITTED = "submitted"

    def __str__(self) -> str:
        return str(self.value)
