from enum import StrEnum


class ComputeServerScheduledTasksReasonType3Type1(StrEnum):
    NOT_MANAGED = "not_managed"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
