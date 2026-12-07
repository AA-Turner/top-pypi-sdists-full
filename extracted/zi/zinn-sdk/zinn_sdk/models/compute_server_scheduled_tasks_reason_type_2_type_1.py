from enum import StrEnum


class ComputeServerScheduledTasksReasonType2Type1(StrEnum):
    NOT_MANAGED = "not_managed"
    UNREADABLE = "unreadable"

    def __str__(self) -> str:
        return str(self.value)
