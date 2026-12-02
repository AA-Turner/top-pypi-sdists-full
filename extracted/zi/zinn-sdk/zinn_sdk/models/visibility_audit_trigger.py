from enum import StrEnum


class VisibilityAuditTrigger(StrEnum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
